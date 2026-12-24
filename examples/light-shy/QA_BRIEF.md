# First playable v0.1: acceptance test
Role: qa-tester   Project: the project folder   Report: Docs/Briefs/first-playable-qa_REPORT.md
Read first: CLAUDE.md, Docs/DESIGN.md sections 4, 5, 10.1, 10.2, 11
Tools: UnityMCP (instance Project_LightShy@1a520ce4, you are its only user), ffmpeg

## Goal
An independent verdict on whether v0.1 does what the design says. Try to break it; do not just re-confirm the maker's tests.
Time: a focused pass, not an exhaustive one. Report bugs, do not fix or edit game code or assets.

## Where things are
- Rules: `Assets/_Game/Scripts/Gameplay/Simulation/` (plain C#, `NightSim.Step`). Scene: `Assets/_Game/_Levels/Night01.unity`.
- Maker's EditMode tests: `Assets/_Game/Scripts/Tests/NightRulesTests.cs`. Read them critically: does each prove its check?
- `NightRunner.CommandSource` replaces player input; `AutoKeeper` (Tests) is a scripted player for it.

## Practical notes
- The Editor is unfocused: after entering Play, set `Application.runInBackground = true` and call `NightRunner.SetPaused(false)`
  (the game pauses on lost focus by design). `execute_code` is C# 6: write `UnityEngine.Object`.
- Use a simulated keyboard/gamepad through the Input System for the input checks, not CommandSource. Remove added devices after.
- Speed up waiting with `Time.timeScale`. Leave Play mode at the end, no scene or asset changes left behind.

## Acceptance (each with evidence)
1-6. The six checks of DESIGN.md 10.2.
7. In Play mode with simulated keyboard: run, creep, diagonal, restart (R mid-night and Enter after losing), practice (Tab, on and off), pause (Esc).
   With a simulated gamepad: creep, run, restart, practice, pause.
8. In Play mode: win panel, lose panel, each reachable cause line, wreck marks, ships-to-come count, cow "Moo." show correctly and
   nothing is cut off or overlapping (16:9 and one other aspect ratio).
9. Every number in 10.1, the routes table, the ship order and section 8 matches the data assets.
10. Starting from `Bootstrap.unity` reaches the night. Console has no errors or warnings from our code. The playtest log is written and correct.

## Evidence
`Docs/Briefs/first-playable/`: 4-6 PNG screenshots at 1280x720 (calm + tail, beam on rock, a wreck line, win, lose, practice) and one
GIF (640 px, under 3 MB) of a scare, bolt and rescue. Raw frames go in `Temp/`. Look at every image yourself.
Do not commit. List what you could not test (sound by ear, a real gamepad, how it feels).
