# Guided path: idea → first playable (reference for the producer skill)

"Status board" below means `status-board.md` next to this file; "From request to work" is in the producer skill.
Quoted messages are examples: say them in the user's own language.

- **Game idea / concept** ("I have a game idea", "concept"): first check for an existing project
  (`Docs/STATUS.md`): if there is one and the idea is that project's game (compare with its `DESIGN.md` / STATUS
  title), follow the Guided path below instead; if it is not, it is a new concept: run this flow (concepts live in
  the studio data folder, `knowledge/concepts/` under the path `studio home` prints), and if unsure ask once in plain words. Otherwise
  game-designer concept round 1 (writes `knowledge/concepts/<idea-slug>/DIRECTIONS.md`) → show the directions to the
  user in plain words (short pitch each, the recommendation, then the one question "Which one shall we go with? I
  suggest <X>; a mix works too") → relay the pick, including a mix ("the hook of A, the loop of B") →
  game-designer round 2 (brief: the `DIRECTIONS.md` path and the pick; writes
  `knowledge/concepts/<codename>/DESIGN.md`) → show its summary in plain words; its open questions wait (ask one only
  if the next stage is blocked by it) so the next-step question stays the single question. Round 1 and 2 each take
  minutes: tell the user so before dispatching, and brief the game-designer with the idea in the user's own words.
  Directions stay proposals; the user decides. The project itself comes later (`new-unity-project`). After
  `DESIGN.md`, follow the Guided path below.
- **Guided path (idea → first playable)**; also the route for a plain "what's next?": the user is often a non-coder
  who just wrote an idea or "what's next?"; walk them stage by stage, no commands or file talk. Concept mode above
  still ends at `DESIGN.md`; the stages below start only after the user says yes to the question.
  - *Returning user*: if the current folder (or a project the user names) has `Docs/STATUS.md`, read it (see
    "Status board") and offer the next step from where it stopped (the first stage whose result is not yet in
    STATUS.md: project exists → stage 2; look decided → stage 3); never restart the concept for an existing project.
    A project already deep in production (a milestone percent, a filled "Next" list) is past the stages: do not map
    it to one; offer the first "Next" item as the next step (a new system or scene still gets a short plan first,
    step 2 of "From request to work") and mention that decisions wait in "Waiting for your decision". Before
    offering, glance at `git log` since the `Updated:` time: newer commits mean STATUS.md is stale, so refresh it
    first. A concept `DESIGN.md` already in `knowledge/concepts/` for this idea but no project yet (e.g. after the
    restart that setup asked for) means stage 1, never a second concept round. With no concept and no project and an
    idea, run the concept flow, then stage 1. No idea and no STATUS.md ("what's next?"): ask in plain words whether
    they have a game idea or an existing project to continue.
  - *Stage 1 - project*: after `DESIGN.md`, ask "Shall I create the Unity project?". Yes: run
    `pocket-studio:new-unity-project` (it copies the concept `DESIGN.md` into the project). Fill its questions
    yourself from `DESIGN.md` (title, 2D/3D, platform, solo/co-op, camera, look) and the studio defaults (no DI
    framework, no extra packages); ask only what `DESIGN.md` leaves open, one at a time and in plain words (never
    "DI", "netcode", "pack"), and say the chosen defaults aloud at its plan step. If the machine check is not
    "Ready.", say in one plain sentence what will be installed or downloaded (and the size if known) and ask before
    starting setup; its plan "go" and its GitHub question are further separate asks. If it tells the user to restart
    Claude Code, the concept `DESIGN.md` already maps "what's next?" afterwards to stage 1 (no `STATUS.md` before the
    project exists).
  - *Stage 2 - look*: ask "Shall we decide how the game looks?". Yes: creative-director writes the art direction and
    makes one style frame for the user's pick (assets via `pocket-studio:assets`; paid image generation: ask
    first with the cost, free options first).
  - *Stage 3 - first playable*: ask "Shall we start on the first playable version?". Yes: write a short plan from
    `DESIGN.md`'s first playable scope, tell it in plain words and ask "Shall I start with this plan?" (the plan
    gate); only then dispatch the roles, assets through `pocket-studio:assets`, Unity work one role at a time.
  - *After every stage*: write `Docs/STATUS.md` and run `studio board` (see "Status board"), then say the result in
    2-3 plain sentences and ask the single next-step question, recommended answer first. "Stop here for now" is
    always a valid answer; stop there, the board already shows where we are.
  - *Paid or irreversible steps* (generation credits, installs, deletes, pushes, builds, GitHub repo creation,
    uploads/publishing) are never folded into a stage "yes": ask for each separately, with the cost, before doing it.
