# Report: relight a lamp post

## Result
Status: DONE — posts can be relit and burn out; values come from `LampConfig`.

## Changes
- `Assets/_Game/Scripts/Gameplay/LampPost.cs`: hold, light and burn-out logic.
- `Assets/_Game/Settings/LampConfig.asset`: radius 3 m, hold 1 s, burn 25 s.

## Evidence
- [VERIFIED] `tests.txt` — EditMode run, 4 passed
- Acceptance 1: PASS — `HoldLongEnough_Lights`, `ReleasedEarly_StaysDark`
- Acceptance 2: PASS — `BurnTime_TurnsOff`
- Acceptance 3: PASS — `Values_ComeFromConfig`
- Acceptance 4: PASS — `tests.txt`

## Needs approval
- none

## Open questions
- Should a relit post burn longer the second time? Recommended default: no.

## Follow-ups
- audio-designer: ignite and burn-out sounds.
