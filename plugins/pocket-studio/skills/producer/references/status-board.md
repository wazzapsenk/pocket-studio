# Status and the board (reference for the producer skill)

## Status requests

"Where are we / how are we doing against the plan / show the board": go to **Status board** below: refresh
`Docs/STATUS.md` from the plan docs (`Docs/DESIGN.md` milestone table or its `Status:` line, `Docs/*_PLAN.md`,
latest `Docs/Briefs/*_REPORT.md`), `git log` since the last status and `git status` (docs lag the repo: work
committed after a note said "not committed", or changed files with no report yet = in progress), open questions,
then show the board.
Content in the user's own language: done (with evidence), in progress (role/where), blocked (on what), next 3
steps. Don't re-plan unless asked.

## Status board (`Docs/STATUS.md` → `Docs/STATUS.html`)

One page per game that answers "where are we now?" with previews. You write `Docs/STATUS.md`, then run
`studio board <project> --no-open` yourself (it writes `Docs/STATUS.html` and prints its path; exit 1 if
`STATUS.md` is missing). Show the page in the Claude desktop app's own browser pane, not the user's default
browser: call the built-in browser tool `preview_start` with
`url: file:///<printed path with forward slashes>`. Only when this session has no built-in browser tools (e.g.
the terminal CLI), run `studio board <project>` without `--no-open` so the default browser opens it. The user
never types the command and may be a non-coder: after the board opens, reply in two or three plain
sentences in their language (where we are, what waits for their decision), no file talk.

**When**: rewrite it at the end of every session that changed the game, and whenever the user says
"where are we" / "show the board". If `Docs/STATUS.md` doesn't exist, write the first one from the plan
docs (`DESIGN.md`, `*_PLAN.md`, `RESUME_NOTES.md`, recent `*_REPORT.md`) and say what you based it on.
Judge "where we are" yourself (plans change direction); don't just echo the newest file.

**Format** (fixed English headings and line labels, the renderer reads them; the text under them is in the user's
language):

```
# Status — <Game>
Updated: <YYYY-MM-DD HH:MM>
Milestone: <name> — <0-100>%
## Now
<2-4 plain sentences: where we are>
## Done
- <item> (<date>)
## Next
- <item>
## Blocked
- <item — on what>
## Waiting for your decision
- <question for the user>
## Previews
- <path relative to the repo root> — <caption>
```
The percent is a whole number 0-100, and the `Updated:` / `Milestone:` lines sit above the first `##`.

**Percent**: your own estimate for the milestone; the last sentence of "Now" says what it rests on (what is
done, what is left). **Decisions**: each question with the default that applies if the user doesn't answer.

**Previews**: pick 4-8 items: the latest evidence from reports, contact sheets, style frames, in-game
screenshots, GIFs or short videos. Never a raw frame folder. Repo-relative paths; check each file exists.
Evidence images are often kept out of git (`.gitignore`); previews stay local files; on another computer the page
says that they are not on this computer. Prefer git-tracked images when one fits equally well.

**Commit**: `STATUS.md` and `STATUS.html` follow the commit gate (producer skill, step 7): the project's CLAUDE.md,
else ask.
