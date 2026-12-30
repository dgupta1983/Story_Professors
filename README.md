# The Story Professors

Paste in a story. A panel of AI English professors marks it, rewrites it, marks each other's
versions without knowing who wrote them, argues, and votes for a winner. You watch it happen in a
lecture hall in your browser.

## Start

    python3 app.py            # opens the contest page in your browser
    python3 app.py --demo     # scripted professors, to see the animation without using any AI
    python3 test_contest.py   # check the rules still work

You need Python 3, and for the default panel: Claude Code (signed in), the Antigravity CLI `agy`
(signed in) and Ollama running with `llama3.2:3b`. Claude and Gemini use counts towards your plans.

## How a contest works

1. **First marks.** Each professor marks the original for plot, characters, language, feeling and
   originality.
2. **Rewriting.** Each one corrects it and improves it. You choose how bold they may be.
3. **Swapping papers.** Everyone marks the original and the others' versions, with no names shown.
4. **The argument.** Names are revealed and each professor speaks twice.
5. **The vote.** Most votes wins. Nobody marks or votes for their own version, and the original can
   win. If votes are tied, the version that gained most over the original in the blind marks wins.

## Mature stories

Tick the 18+ box to enter stories with strong language, violence or adult sexual themes. Without it,
stories with strong language are refused, and the contest stops if the professors find mature content.
Saved 18+ contests ask again before opening.

- The box is a promise, not an identity check. Add a real age check before putting this online.
- Never allowed, with or without the box: sexual content involving anyone under 18, or about a real
  person. The professors check for this, but AI checks can make mistakes.
- Small local models judge content poorly, so a local-only panel gets a stricter check: any story with a
  sexual scene that also mentions a child, a teenager or an age under 18 is refused, even if unrelated.
- Claude and Gemini follow their own content rules. A professor who declines sits out that step and
  the contest carries on.

## Privacy

Stories go to Anthropic if you pick a Claude professor and to Google if you pick a Gemini one. With
only local professors, nothing leaves your computer. Contests are saved in `runs/`, which git ignores.

## Change it

- `professors.json`: names, subjects, ways of talking, looks and which AI plays each one. Hair styles
  are `side`, `puff`, `bob`, `bun`, `beard` and `long`.
- Top of `contest.py`: what is marked, story length, and how many times each professor speaks.

## License

MIT. See [LICENSE](LICENSE).
