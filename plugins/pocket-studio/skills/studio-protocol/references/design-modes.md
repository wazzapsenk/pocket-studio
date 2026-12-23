# Game designer modes: playtest & tuning, level / stage spec

Loaded by `game-designer` for two jobs besides feature specs and concept mode. Both end in a document and a proposal;
the owner decides, the builders and qa-tester act. Paths are the project's (`Docs/Playtest/`, `Docs/Specs/`,
`Docs/Briefs/`); nothing here is machine-specific.

## 1. Playtest & tuning

Trigger: "playtest results", "balance", "too easy / too hard", "tune the economy", a survey or bot-run result to digest.

**Inputs** (read them all, say which ones you did not have):
- bot / scripted runs: seed-stamped result JSON and markdown (seeds per system or scenario, run length, outcome, time
  scale), layout or generator audits, baselines from an earlier milestone (e.g. a `*_BASELINES_REPORT`);
- player answers, if the project collects them (no studio format exists yet: ask for the file); never treat a seed
  audit or a test checklist as player answers;
- telemetry or analytics exports, owner and tester notes, qa-tester bug reports (bugs are not balance: route them out);
- the current numbers: `.asset` / ScriptableObject values and constants, read-only (Grep/Read, UnityMCP read-only).

**Method**
1. Group findings by pillar (from `Docs/DESIGN.md`), not by file. Each finding: what happened, evidence (file, run id
   or seed, quote), how many sessions/players, confidence.
2. Label small samples plainly ("3 sessions: a direction, not proof"); never present one run as a trend, never invent
   percentages. Separate "players said" from "the numbers show".
3. Proposed values table, one row per change:

   | Field (SO/constant path) | Current | Proposed | Formula / reason | Expected effect |
   |---|---|---|---|---|

   Formulas are computed in Python, with sample values at the low, typical and high end; economy changes show the
   resulting income / cost / time-to-goal curve, not only the new constant. Change few values at once so the next
   measurement is readable; list what you deliberately left alone.
4. **Re-measure plan for qa-tester**: name exactly what to measure and how (same seeds as the baseline, N runs,
   which metric: completion time, fail rate, resource at minute X, survey question Q), and the pass band that would
   count as "fixed". Without that the tuning is a guess.
5. Owner decides. Two or three options when the values trade one pillar against another; the decision goes to the
   user through the producer in plain words in their language: what changes and what it will feel like, no field names or paths.

**Output**: `Docs/Playtest/<round>_FINDINGS.md` (or the brief's path): evidence list, findings by pillar, values table,
re-measure plan, open questions. In the language the project's docs use.

**Never**: edit `.asset` / SO values or constants (unity-developer applies approved rows); copy numbers from a
reference game; call a tuning "done" before the re-measure.

## 2. Level / stage spec

Trigger: "level", "level design", "stage", "room / building layout", a level or generator that needs a design before
anyone builds it. A spec the builders can build without guessing, in the shape of the project's stage briefs.

**Sections**
1. **Goal**: what this level or stage teaches or tests, which pillar, how long it should take, what "won" looks like.
2. **Player path and beats**: the route from entry to exit as numbered beats (setup, rising action, peak, release);
   where the player learns, chooses, fails; pacing in seconds or minutes; co-op: what each player does.
3. **Camera framing and sightlines**: camera angle and distance as the game uses them, what must be visible from each
   beat, what is hidden on purpose, occlusion and wall-cutaway rules, readability at the minimum viewport. A rough
   top-down sketch (ASCII or described grid) is enough.
4. **Interactables**: each object, its state machine in one line, where it sits, what it needs (links to the SO / prefab
   that exists or must be made), failure and reset behaviour.
5. **Dressing list**: props and set pieces by zone with quantity, size class and **asset source** for each (existing
   in project / owned pack / to be made); sourcing goes through `pocket-studio:assets`. No source named, no item.
6. **Generator rules** (only for procedural levels, like address / room / factory generators): inputs (seed,
   difficulty tier, size, room kinds), constraints (min/max sizes, adjacency, door and path rules, budget of
   props or hazards), **invariants to test** (always solvable, every room reachable, no overlapping volumes, same seed =
   same layout, hazard count within budget), and what the output is (scene content, data, both). Invariants are
   written as checks QA or an EditMode test can run over many seeds.
7. **Acceptance checks**: observable, testable lines (path completable in the target time, sightline X holds, N
   interactables respond, frame budget on the target PC, generator invariants pass for M seeds).
8. **Out of scope** and **open questions** for the owner.

**Builders** (name them in the spec): `unity-developer` (playable layout, interactables, generator code, prefab/SO wiring),
`blender-environment-artist` (modular kits, props, architecture; dresses the scene in Unity from the dressing list
and approved prefabs, `pocket-studio:assets` `route-scene-assembly.md`), `technical-artist` (lighting, materials, VFX,
budgets), `2d-artist` (2D stage art and dressing sprites), `ui-ux-engineer` for any HUD on the level;
`qa-tester` verifies the acceptance checks.

**Output**: `Docs/Specs/<level-or-stage>.md` (or the brief's path), in the language the project's docs use;
player-facing strings in English.

**Never**: place assets or edit scenes yourself; invent an asset source; promise a generator rule you cannot state as a
testable invariant.
