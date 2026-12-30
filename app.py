#!/usr/bin/env python3
"""The Story Professors: paste a story and watch AI professors mark it, rewrite it and argue.

    python3 app.py            open the contest page in your browser
    python3 app.py --demo     scripted professors, to see the animation without using any AI
"""
import argparse
import json
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from contest import BOLDNESS, MAX_WORDS, MIN_WORDS, Contest, check_story

HERE = Path(__file__).resolve().parent
RUNS = HERE / "runs"
DEMO = False
LOCAL = {"127.0.0.1", "localhost"}
busy = threading.Lock()   # one contest at a time, so a small computer can keep up
stop = threading.Event()
current = ""


def professors():
    return json.loads((HERE / "professors.json").read_text())


def load(path):
    lines = path.read_text().splitlines(keepends=True)
    # the last line can be half-written while a contest is running
    events = [json.loads(x) for x in lines if x.endswith("\n")]
    done = bool(events) and events[-1]["type"] in ("winner", "stopped")
    return {"events": events, "done": done, "live": not done and path.name == current}


def past():
    out = []
    for p in sorted(RUNS.glob("*.jsonl"), reverse=True):
        try:
            with p.open() as f:
                head = json.loads(f.readline())
            out.append({"name": p.name, "mature": head["mature"],
                        "title": "18+ story" if head["mature"] else head["title"]})
        except (ValueError, KeyError):
            continue
    return out


def begin(form):
    """Starts a contest in the background. Returns (file name, problem)."""
    global current
    story, title = str(form.get("story") or ""), " ".join(str(form.get("title") or "").split())[:100] or "Untitled"
    mature = form.get("mature") is True
    problem = check_story(story, mature) or check_story(f"{title} " + "word " * MIN_WORDS, mature)
    if problem:
        return "", problem
    chosen = form.get("professors") if isinstance(form.get("professors"), list) else []
    profs = [p for p in professors() if p["id"] in chosen]
    if not 3 <= len(profs) <= 5:
        return "", "Choose 3 to 5 professors."
    boldness = form.get("boldness") if form.get("boldness") in BOLDNESS else "improve"
    if DEMO:
        profs = [{**p, "provider": "demo", "label": "Scripted", "wait": 1} for p in profs]
    if not busy.acquire(blocking=False):
        return "", "A contest is already running. Wait for it to finish, or stop it."
    stop.clear()
    RUNS.mkdir(exist_ok=True)
    path = RUNS / f"{time.strftime('%Y%m%d-%H%M%S')}.jsonl"
    log = path.open("w")
    current = path.name

    def emit(kind, **data):
        log.write(json.dumps({"type": kind, **data}) + "\n")
        log.flush()

    def work():
        try:
            Contest(title, story, mature, boldness, profs, emit, stopped=stop.is_set).run()
        finally:
            log.close()
            busy.release()
    threading.Thread(target=work, daemon=True).start()
    return path.name, ""


class Handler(BaseHTTPRequestHandler):
    def local(self):
        """Only this computer's own page may use the app, not other websites open in the browser."""
        host = (self.headers.get("Host") or "").rsplit(":", 1)[0]
        origin = self.headers.get("Origin")
        return host in LOCAL and (not origin or urlparse(origin).netloc == self.headers.get("Host"))

    def do_GET(self):
        if not self.local():
            return self.send_error(403)
        url = urlparse(self.path)
        if url.path == "/":
            return self.reply((HERE / "page.html").read_bytes(), "text/html; charset=utf-8")
        if url.path == "/api/setup":
            return self.json({"professors": professors(), "past": past(), "demo": DEMO,
                              "min": MIN_WORDS, "max": MAX_WORDS, "running": current if busy.locked() else ""})
        if url.path == "/api/contest":
            name = parse_qs(url.query).get("name", [""])[0]
            path = {p.name: p for p in RUNS.glob("*.jsonl")}.get(name)
            if path:
                return self.json(load(path))
        self.send_error(404)

    def do_POST(self):
        if not self.local() or self.headers.get("Content-Type") != "application/json":
            return self.send_error(403)
        size = int(self.headers.get("Content-Length") or 0)
        if size > 200_000:
            return self.json({"problem": "That story is too long."}, 413)
        try:
            form = json.loads(self.rfile.read(size) or b"{}")
            assert isinstance(form, dict)
        except (ValueError, AssertionError):
            return self.send_error(400)
        if self.path == "/api/start":
            name, problem = begin(form)
            return self.json({"name": name, "problem": problem}, 400 if problem else 200)
        if self.path == "/api/stop":
            stop.set()
            return self.json({})
        self.send_error(404)

    def json(self, data, status=200):
        self.reply(json.dumps(data).encode(), "application/json", status)

    def reply(self, body, kind, status=200):
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="AI professors mark, rewrite and argue about your story.")
    ap.add_argument("--demo", action="store_true", help="scripted professors, no AI")
    ap.add_argument("--no-open", action="store_true", help="don't open the browser")
    ap.add_argument("--port", type=int, default=8770)
    args = ap.parse_args()
    DEMO = args.demo
    try:
        server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    except OSError:  # port busy: let the system pick a free one
        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    url = f"http://127.0.0.1:{server.server_port}/"
    print(f"The Story Professors: {url}\nPress Ctrl+C to close.", flush=True)
    if not args.no_open:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print()
