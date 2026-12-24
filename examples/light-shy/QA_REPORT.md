## Result
Status: DONE. Verdict on v0.1: **NOT ACCEPTED**. The rules are solid, but the beam is invisible while a ship is coming in, which is when the player needs it.
7 of 10 items pass; 3, 6 and 8 fail. Tested on the uncommitted working tree on top of 9bca48e, in the Editor (DX11), not in a build.

## Acceptance
- Acceptance 1 (still or circling never scares): PASS. [VERIFIED] 16 exact circles at 3 units (4 places, run and creep, both ways): 0 scares. Maker's standing-still tests pass. See note N1.
- Acceptance 2 (same approach, same end): PASS. [VERIFIED] 20 scripts x 10 runs: difference 0 units, 0 degrees. Simulation level, not hand-played.
- Acceptance 3 (never in sea or tower; second cornered scare always slips past): **FAIL** on the second half. [VERIFIED] 400 random nights: light never closer than 0.600 to the shore or 1.201 to the tower centre (limits 0.6 and 1.2). But 1263 of 5740 slips stopped before reaching the keeper (bug 3).
- Acceptance 4 (1.5 s docks, less wrecks): PASS. [VERIFIED] Lit time counted separately from the game's own ring: 738 saved, 1191 wrecked, 0 mismatches. Longest lit time that still wrecked 1.48 s.
- Acceptance 5 (doing nothing loses at ship 3): PASS. [VERIFIED] Play mode: lost at 76.02 s, 3 ships, 3 wrecks.
- Acceptance 6 (cause line matches what happened): **FAIL**. [VERIFIED] The code follows the table in DESIGN 5.3, but the "Too far away" line is untrue when the beam points elsewhere (bug 2).
- Acceptance 7 (controls): PASS. [VERIFIED] Simulated keyboard: run 5.00, creep 1.50, diagonal 5.00, arrows, both Shifts, R mid-night / in practice / while paused, Enter after losing, Tab on and off, Esc on and off (clock stops). Simulated gamepad: 0.15 still, 0.25 and 0.58 creep, 0.65 and diagonal run, Y, A after losing, Select on and off, Start on and off.
- Acceptance 8 (screens): **FAIL**, cosmetic. [VERIFIED] 16:9, 4:3 and 21:9 looked at. Win, lose, pause, practice, marks, count, "Moo." and all four cause lines appear and nothing is cut off, but the cause line touches the south-west rock in 16:9 and 21:9 (bug 5). The cause lines other than "calm" and "Moo." were only looked at in 16:9.
- Acceptance 9 (numbers): PASS. [VERIFIED] 10.1, routes, ship order and section 8 (Night 1 fields) all match the assets. `wind` and `hidingOn` are absent, as they are out of v0.1. Not in the design: `detourWidth` 1.2 and a fourth cause line (bug 6).
- Acceptance 10 (Bootstrap, console, log): PASS. [VERIFIED] Bootstrap loads Night01 and makes it active; console empty for the whole session; log rows match the runs (scares, rock lit, saved, wreck cause, end).

Maker's tests: full EditMode run 67 of 67 passed (the count includes tests that are not ours). Gaps: the slip-past test only approaches from inland, so it misses bug 3; no test has an out-of-reach beam aimed the wrong way (bug 2); nothing checks what is drawn (bug 1).

## Bugs, most noticeable first

### 1. [S2] The beam is not drawn while a ship is on its way in
Scene: Night01. Mode: SP
Steps: 1. Start the night. 2. Tap D so the light bolts east. 3. Look between the light and the rock.
Expected: a see-through yellow wedge from the moment of the scare. Actual: no wedge; only the rock and ring react. The wedge pops in when the ship is saved or wrecked. In practice (no ships) it is fine.
Evidence: `02_BUG_beam_missing_while_ship_incoming.png`, `scare_bolt_rescue.gif` (missing from the scare at 1.04 s to the rescue at about 2.86 s), compare `03_practice_beam_on_rock.png`.
Repro rate: every capture taken with a ship incoming (3 aspect ratios, the 25 fps recording, the cow shot).
Cause: the wedge shares `Shapes.mat` with the sprites but sets no texture of its own (`Views/BeamView.cs:21-40`). Hiding the ship's route dots, turning the SRP Batcher off, or giving the beam its own white `_MainTex` each brought it back. [INFERRED] It picks up the dot's texture, whose corner is transparent.
Not checked in a build. Owner: unity-developer

### 2. [S3] "Right idea. Too far away." when the beam points the wrong way
Steps: 1. Let the first (East) ship come close. 2. About 1.5 s before the crunch, scare the light west.
Expected: a line about the wrong direction. Actual: "Right idea. Too far away." with the beam on the west rock.
Evidence: `04_BUG_wreck_line_right_idea_wrong_side.png` (keeper and light were placed by script). In random play 677 of 722 such lines came with the beam off target; real players will differ.
Area: `Simulation/ShipSim.cs:77` checks distance only, as DESIGN 5.3 says. It works against the "Blame" check in 10.3. Owner: game-designer, then unity-developer

### 3. [S3] The second cornered scare does not always get past the keeper
Steps: 1. Light at (1.41, 3.33), just right of the tower. 2. Keeper at (3.00, 3.70), near the shore. 3. Creep at the light, stop 1 unit away.
Expected: it slips past. Actual in this example: cornered at 0.02 s, slip at 0.42 s of 1.12 units with the keeper 1.00 away, so it only just passes. From seed 1 of the random run: light (1.41, 3.33), keeper (2.99, 3.74), slip 1.07 of 1.63 units, so it stops short. Some slips were 0 units, e.g. light (-1.56, 3.78), keeper (-1.99, 4.01).
Repro rate: 1263 of 5740 in random play; 0 of 214 when always charging straight at the light. It needs the keeper close to the shore or tower.
Area: `Simulation/LightSim.cs:116`. DESIGN 4.3 rule 5 allows the stop ("Rule 4 still applies"), 10.2 says "always": the two need to agree. Owner: game-designer

### 4. [S3] Alt+Tab can throw away the night
Steps: 1. Play a night. 2. Press Alt+Tab.
Expected: the game pauses. Actual with simulated keys: Tab switches to practice and the night is lost.
[INFERRED] for real use: it depends on Windows passing Tab to the game before focus leaves; try it by hand.
Area: `NightRunner.cs:36`, Tab binding in `LightShyControls.inputactions`. Owner: unity-developer

### 5. [S4] The cause line touches the south-west rock, and the wreck there
Steps: lose any ship with "Your light was calm. Too calm." or "Lovely beam. Wrong direction." in 16:9.
Evidence: `06_lose.png`. Worst when the south-west ship itself wrecks. Fine in 4:3.
Area: `Hud.prefab`, Message. Owner: ui-ux-engineer

### 6. [S4] Small text points
- After a win the prompt still says "try again" (`05_win.png`), and the controls line is hard to read on the dawn colour.
- The controls line lists no gamepad buttons, so practice (Select) and restart (Y) can't be discovered on a pad.
- "Right rock. Too late." is not in DESIGN 5.3, which would give "Wrong direction." The new line is truer; the design should adopt it.
- W plus Right arrow (mixing the two key sets) moves only up.

## Notes on feel (not bugs)
- N1. Circling the calm light at its start point runs into the tower. Sliding along it turns the keeper inward and can scare the light (seen at 3.25 units while the held key pointed sideways).
- N2. Holding run into a light pinned at the shore lights the rock for only 0.40 s before it slips past. The player must let go at once to use the "re-aim" trick.

## Evidence
`Docs/Briefs/first-playable/`: 6 PNG (1280x720) and `scare_bolt_rescue.gif` (640 px, 0.19 MB), all looked at; the GIF through a 12-frame strip.
There is no picture of the beam on a rock with a ship coming in, because of bug 1; the practice shot stands in for it.

## Not tested
Sound by ear (the five clips are assigned and not silent), a real keyboard or gamepad, how it feels, a player build, real Alt+Tab, the light "yawn" on a win (no code for it found; the dawn is there).
Losing focus was tested by calling the game's focus handler: it pauses and stays paused.

## Needs approval
- none

## Open questions
- Bug 2: only say "Right idea" when the beam is aimed at the rock? Recommended default: yes.
- Bug 3: accept slips that stop at the shore or tower and reword 10.2? Recommended default: yes for v0.1, then watch for it in the playtest.

## Follow-ups
- Fix bug 1 before anyone playtests, then re-check it with a ship on each route and in a build → unity-developer, qa-tester

Editor left in Edit mode with Night01 open. Hashes of everything under `Assets/` and the git status were unchanged after the Play session. One playtest log from this session (23-09-06) stays in the game's log folder.

---
## Maker's follow-up (2026-12-23, after this report; not re-tested by qa-tester)
| Bug | What was done | Checked by |
|---|---|---|
| 1 Beam missing | Fixed: beam and ring use their own material with a solid texture | Whole recorded night in Play mode, beam drawn with ships incoming |
| 2 "Too far away" while aimed wrong | Fixed: that line now needs the right aim; DESIGN 5.3 updated | New EditMode test |
| 3 Slip stops short of the keeper | **Not changed, still FAIL as 10.2 is worded.** Design conflict (rule 4 against "always"), owner decides | - |
| 4 Alt+Tab starts practice | Fixed: practice is now P | Simulated keys: P switches, Tab does nothing |
| 5 Line touches the rock | Fixed: line moved to the top, result panel below the island | Screenshots, 16:9 only |
| 6 Text, W + Right, yawn | Fixed: "play again", gamepad buttons listed, mixed keys work, yawn added | Screenshots, simulated keys |

EditMode after the fixes: 67 of 67 pass. Screenshots 02_beam_on_rock, 03, 04_wreck_line, 05, 06 and the GIF were retaken after the
fixes; the two `BUG` pictures and 01 are from before.
