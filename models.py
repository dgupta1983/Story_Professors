"""Connects each kind of AI model to the contest. Every function returns the answer as a dict."""
import json
import os
import subprocess
import tempfile
import urllib.request

TIMEOUT = 300  # seconds per answer; rewriting a story takes a while

# The command-line tools run in an empty folder so models can't see your files.
_EMPTY = tempfile.mkdtemp(prefix="professors-")


def _run(cmd, stdin=""):
    # Drop API keys so the Claude and Gemini tools use your subscriptions, not paid API billing.
    env = {k: v for k, v in os.environ.items()
           if k not in ("ANTHROPIC_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY")}
    p = subprocess.run(cmd, input=stdin, capture_output=True, text=True,
                       timeout=TIMEOUT, cwd=_EMPTY, env=env)
    if p.returncode:
        raise RuntimeError((p.stderr or p.stdout).strip()[-400:] or f"exit code {p.returncode}")
    return json.loads(p.stdout)


def _parse(text):
    """Pull the JSON object out of a reply, even if there is text around it."""
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise ValueError(f"no usable answer: {text[:200]!r}")
    return json.loads(text[start:end + 1], strict=False)


def claude(prof, rules, task, schema):
    out = _run(["claude", "-p", "--model", prof["model"], "--system-prompt", rules,
                "--json-schema", json.dumps(schema),
                "--tools", "", "--strict-mcp-config", "--setting-sources", "",
                "--no-session-persistence", "--output-format", "json"], stdin=task)
    if out.get("is_error"):
        raise RuntimeError(str(out.get("result"))[:400])
    return out.get("structured_output") or _parse(str(out.get("result")))


def gemini(prof, rules, task, schema):
    out = _run(["agy", "-p", f"{rules}\n\n{task}", "--model", prof["model"],
                "--mode", "plan", "--sandbox", "--disable-slash-commands",
                "--output-format", "json", "--json-schema", json.dumps(schema)])
    if out.get("status") != "SUCCESS":
        raise RuntimeError(str(out.get("error") or out.get("status"))[:400])
    return out.get("structured_output") or _parse(out["response"])


def ollama(prof, rules, task, schema):
    body = {"model": prof["model"], "stream": False, "think": False, "format": schema,
            "messages": [{"role": "system", "content": rules}, {"role": "user", "content": task}],
            "options": {"num_ctx": 10240, "num_predict": 2600}, "keep_alive": "10m"}
    req = urllib.request.Request("http://localhost:11434/api/chat", json.dumps(body).encode(),
                                 {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        return _parse(json.load(r)["message"]["content"])


PROVIDERS = {"claude": claude, "gemini": gemini, "ollama": ollama}


def ask(prof, rules, task, schema):
    return PROVIDERS[prof["provider"]](prof, rules, task, schema)
