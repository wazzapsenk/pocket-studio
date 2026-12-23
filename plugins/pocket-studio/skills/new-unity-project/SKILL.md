---
name: new-unity-project
description: Pocket Studio flow for starting a new game's Unity project - "I'm starting a new game, set up the Unity project", "new game / new project", "empty game project", "new Unity project", "set up / bootstrap a new game". Checks and fixes the machine first (`studio setup`), asks the inputs, plans, then builds a consistent project (folders, packages, settings, Bootstrap scene, MCP, studio rules) with `studio new-project`. Use this instead of Unity's own new-unity-project skill for studio projects.
---

# New Unity project (studio flow)

Load `pocket-studio:studio-protocol` first. The deterministic work is `studio setup` and `studio new-project`
(the plugin's `studio` command is on PATH); this skill only holds the conversation. Projects go to the game
projects folder `studio setup` stored (`--parent` overrides) — say the folder before running.
For Unity CLI mechanics and troubleshooting use the skills `unity:unity-cli` and
`unity:unity-package-management` when they are installed; do not copy their content here.

The person may not be technical. Use plain words in the user's own language (quoted messages here are examples);
**never** mention SSH, PATH, environment variables, credentials or command lines to them. Logins happen only in the
windows the tools open; never type or store a password or token.

## 0. Machine check (every time, before any game question)

Run `studio setup --check` (fast, offline-safe, never prompts). It checks Python, Git, Git LFS, uv, Unity Hub, Unity
CLI, Unity sign-in, a Unity 6 editor and the game projects folder. Exit 0 ("Ready.") → go to step 1.
On exit 1:
- If the output has `missing: Game projects folder` (no projects folder yet), ask once in chat:
  "Which folder should your game projects live in?" and use the answer as `--repos <folder>`. Otherwise do not ask.
- Before starting, say in plain words what will be installed and what they may have to click, and get a yes: a Unity
  sign-in page may open — sign in there (a free Unity account is enough); the system may ask for permission to
  install — say Yes. The first run can download the Unity editor (~4 GB), so it takes a while.
- Start `studio setup [--repos <folder>]` **in the background** and relay its checklist as it lands
  (`✓ …`, `fixed: …`). Relay the meaning of every `you: …` line (it already says what to click), but leave out
  any technical detail in parentheses or brackets (e.g. `(JSONDecodeError: …)`, `[WinError 2]`) when talking
  to the user.
- When every non-✓ line is `could not check: …` (the internet), do not loop: say the connection seems off and
  ask once whether to continue anyway or try again later.
- Otherwise done when `studio setup --check` says "Ready.".
- If the setup run printed `fixed: …` for a tool (Python, Git, Git LFS, uv, Unity Hub or Unity CLI — not for the
  projects folder), ask the user before the game questions, in plain words, to quit Claude Code completely, including
  from the system tray icon near the clock, and open it again (e.g. "The installs are done. Could you close Claude
  Code completely, also from the icon near the clock, and open it again? Then say 'new game' and we'll carry on from
  here."): the studio's safety checks and this session only see the new installs after a restart.

## 1. Ask (AskUserQuestion takes at most 4 questions per call)

Before asking the title, look for concepts (see the check at the end of this step) so a concept's title can be
offered. Round 1, plain chat (free text): **game title** first (may change before release). Then propose the
**codename** derived from it (permanent: folder `Project_<Codename>`, asmdefs, app id): accented and other
non-ASCII letters to ASCII, every word capitalized and joined, other characters dropped, a leading digit gets `Game`
in front (e.g. "Ring of Fire 2" → `RingOfFire2`, "3 Towers" → `Game3Towers`). The user can change it (letters/digits,
starts with a capital letter). Also ask the **camera/player style** (FPP, TPP, top-down...; recorded only).
The first time only (no `company` in the studio config yet), also ask the **company or developer name** the game
ships under and propose an **app id prefix** from it (e.g. "Blue Fox Games" → `com.bluefoxgames`); both are saved in
the config and not asked again.
Round 2, one `AskUserQuestion`: 2D or 3D; platform (PC/Steam, mobile, both); single player or co-op
(and which netcode: NGO or FishNet); look (stylized or realistic).
Round 3, one `AskUserQuestion`, only for a user who codes (otherwise take the defaults and say so in the plan):
DI (none by default, or VContainer / Zenject); extra packages (none by default; `unitask`, `r3`, `steamworks.net`,
`dotween-pro`, `odin`; the last two are paid Asset Store packages, used only when the user already owns them).
**Environment and character packs**: build the options from `studio new-project sources` (JSON: name, path, source,
pipeline: the Asset Store cache, plus the user's own pack folder when `POCKET_STUDIO_ASSET_PACKS` names one). An empty
list → don't ask. Else show each pack's pipeline; "None" is the default and "Other" lets the user name another.
Packs can be added later.

Check whether a concept `DESIGN.md` from game-designer exists in the studio data folder (see step 3): first
`knowledge/concepts/<codename>/DESIGN.md`; else search each `knowledge/concepts/*/DESIGN.md` for the codename or the
title (the title may have changed since). If more than one fits, ask which concept to use. If none fits but
concepts exist, list them (title + one-line hook) and ask in plain words "Is this game one of these?". Note the
found path for step 3; do not copy yet (no project exists).

## 2. Plan

Write `answers.json` to the scratchpad: `codename, title, dimension (2d|3d), platforms ([pc, mobile]),
look (stylized|realistic), multiplayer (null|ngo|fishnet), di (none|vcontainer|zenject), extras
([unitask, r3, steamworks.net, dotween-pro, odin], default []), camera, environment ([paths]), characters ([paths])`,
plus `company` and `app_id_prefix` the first time. Run
`studio new-project plan --answers <file> [--parent DIR]`. On exit 1 relay the reason (bad codename,
folder exists, no editor/template) and fix the answer. Then **say out loud** every default the plan chose
(editor, render pipeline, template, build target, company, app id, product name, DI, packages), **every item in
`missing`** (owned packs it could not find; the user can download them later in the new project from Window >
Package Manager > My Assets) and, when the plan has `editor.add_modules`, that the Android
module will be downloaded during the run (~2.5 GB). Wait for the user's go.

## 3. Run

Start `studio new-project run --answers <file> [--parent DIR] [--skip step,step]` **in the background**
(it takes long; steps: create, folders, packages, unitypackages, settings, scenes, verify, git, studio, mcp, commit). Report each step result as it lands. Re-running resumes
from `<project>/.studio/new-project.json`. Throwaway/testing runs: `--parent <a scratch folder outside the projects folder> --skip studio,mcp`.
End with the summary: done, skipped, missing (owned packs not found plus each phase's `<step>: …` notes,
e.g. a converter or TMP that was unavailable), and the `verify` highlights (compile errors must be zero).
If `verify` (or any step) fails, relay the listed items (pink materials, wrong setting, compile errors with
the log path), fix them (e.g. Render Pipeline Converter for pink materials), then rerun the same command:
it resumes at the failed step. `--skip verify` only with the user's explicit OK.
After a successful run, if a concept was noted: when `<project>/Docs/DESIGN.md` does not exist, create `Docs/` and
copy the concept's `DESIGN.md` there from the path noted in step 1 (studio data folder: `$POCKET_STUDIO_HOME` or, when
unset, `~/.pocket-studio/`); otherwise leave it and say so. After copying, in the project run
`git add Docs/DESIGN.md` and `git commit -m "docs: concept DESIGN.md"`: the run's own commit is
already done, and step 4 pushes only committed history. Tell the user which happened.
After a successful run tell the user to restart Claude Code (or reload MCP servers) so the new UnityMCP
entry loads, and to open the project in the Unity Editor before the first UnityMCP call.

## 4. Repo (optional)

The project is already a local git repo; a GitHub copy is a backup the user may want. Only when the `gh` CLI is
installed and signed in (`gh auth status`); otherwise say in one line that it can be added later and go on.
The account is the one `gh api user -q .login` returns unless the user names another. Ask:
"Shall I create a private `<account>/Project_<Codename>` on GitHub and upload the project there?" Only on a yes:
`gh repo create <account>/Project_<Codename> --private --source <dir> --push`. Ask before any other push.
The studio data the run wrote (registry entries, project card) stays in the user's `~/.pocket-studio/` folder: never
push it.

## 5. Follow-up

For NGO projects offer Unity Gaming Services (Relay/Lobby) setup as the next task
(`pocket-studio:multiplayer-engineer`). Camera/player style feeds the future controller kit.
