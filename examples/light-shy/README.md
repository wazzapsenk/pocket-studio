# Example: Light Shy (a real game, made with Pocket Studio)

What Pocket Studio wrote on 23 December 2026 from two short messages. Only the links between the files were changed.

> I have a game idea: you are a lighthouse keeper, and the light is running away. A small 2D game for PC.

The studio looked at comparable games, wrote three directions, recommended one and asked one question: [`DIRECTIONS.md`](DIRECTIONS.md), [`steam-meta.md`](steam-meta.md).

> Let's go with A, Light Shy. Keep B's trick of hiding among ordinary lamps for a later night.

It wrote the design, with starting numbers, what is still a guess, and the cheapest test that would prove the idea wrong: [`DESIGN.md`](DESIGN.md).

## Then it was built

> Now build the first playable from Docs/DESIGN.md, section 10: one island, one night, eight ships, plain shapes, all numbers in data assets.

> The rules work, but it still looks like a prototype. Now make it beautiful, and keep the gameplay, numbers and tests exactly as they are.

(Both messages are shortened. The second one also described the look and asked for two rounds of critique.)

| First playable | Painted |
|:--:|:--:|
| ![Circles on a green oval](pictures/1_first_playable.png) | ![A painted island at night](pictures/3_painted.jpg) |

- [`QA_REPORT.md`](QA_REPORT.md): a tester role that had not written the code. Its first verdict was "NOT ACCEPTED": the beam was
  [invisible while a ship was coming in](pictures/2_bug_found_by_the_tester.png). [`QA_BRIEF.md`](QA_BRIEF.md) is what it was asked. Files it names under evidence are not all included here.
- [`STATUS.md`](STATUS.md): the status board after the build.
- [`code/`](code): the C# scripts and tests.

## Play it

[Download the Unity project](https://github.com/wazzapsenk/pocket-studio/releases/download/v0.2.1/light-shy-unity-project.zip), unzip it, add the folder in Unity Hub (Unity 6000.6 or newer), open `Assets/_Game/_Levels/Night01.unity` and press Play.
[Watch the 40 second video](https://github.com/wazzapsenk/pocket-studio/releases/download/v0.2.1/light-shy-pocket-studio.mp4).

It runs in the Unity Editor and has not been built as a standalone game yet. The sounds are placeholders. When the light is cornered twice close to the shore or the tower, it
sometimes stops short instead of slipping past you.

## Time and cost

| Step | Studio's working time | API-equivalent |
|:--|--:|--:|
| Idea and design | 7 min | 2.90 USD |
| New Unity project | 9 min | 1.57 USD |
| First playable, tested | 31 min | 6.44 USD |
| Painted look, two critiques | 51 min | 9.69 USD |

The project step took longer than usual because the studio hit and fixed a bug in the setup script, since corrected in 0.2.1. Claude Opus 5.6 did the work; Codex drew the art on a ChatGPT plan.
Prices and review counts of other games in the design files are a snapshot that the studio partly marked as unverified.

The code is MIT. The drawings and the name Light Shy belong to their creator: learn from them, but please don't release them as your own game.
