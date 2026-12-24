# Pocket Studio

**A whole game studio inside Claude Code.** Write your game idea in one sentence. A producer turns it into a plan, hands each piece to the right
specialist out of 28, checks the evidence, and shows you where the game stands.

[![Light Shy: a beam sweeps over a game made of circles and turns it into a painted one](https://raw.githubusercontent.com/wazzapsenk/pocket-studio/main/media/light-shy.gif)](https://github.com/wazzapsenk/pocket-studio/releases/download/v0.2.1/light-shy-pocket-studio.mp4)

**[Light Shy](https://github.com/wazzapsenk/pocket-studio/tree/main/examples/light-shy) started as one sentence:** *"You are a lighthouse keeper, and the light is running away."* About 100 minutes of studio time later it looked like this.
[Watch the video](https://github.com/wazzapsenk/pocket-studio/releases/download/v0.2.1/light-shy-pocket-studio.mp4) (40 s, no sound) or [download the Unity project](https://github.com/wazzapsenk/pocket-studio/releases/download/v0.2.1/light-shy-unity-project.zip) and play it.

## More games

| | |
|:--:|:--:|
| ![Running back to a stilt house between two giant waves](https://raw.githubusercontent.com/wazzapsenk/pocket-studio/main/media/run-home.gif) | ![A giant wave crashing in front of the porch](https://raw.githubusercontent.com/wazzapsenk/pocket-studio/main/media/wave-hits.gif) |
| First-person chase: the run home ([video](https://raw.githubusercontent.com/wazzapsenk/pocket-studio/main/media/run-home.mp4)) | The wave arrives ([video](https://raw.githubusercontent.com/wazzapsenk/pocket-studio/main/media/wave-hits.mp4)) |
| ![Throwing a rope hook at driftwood](https://raw.githubusercontent.com/wazzapsenk/pocket-studio/main/media/hook.gif) | ![A ghost in a top hat climbing into a bathtub](https://raw.githubusercontent.com/wazzapsenk/pocket-studio/main/media/ghost-in-tub.gif) |
| Rope and hook mechanic ([video](https://raw.githubusercontent.com/wazzapsenk/pocket-studio/main/media/hook.mp4)) | A ghost falls for the bathtub trap ([video](https://raw.githubusercontent.com/wazzapsenk/pocket-studio/main/media/ghost-in-tub.mp4)) |
| ![The sea pulling back and rising into a wave](https://raw.githubusercontent.com/wazzapsenk/pocket-studio/main/media/tide.gif) | ![Night turning into dawn at the house](https://raw.githubusercontent.com/wazzapsenk/pocket-studio/main/media/dawn.gif) |
| Water, foam and sky shaders ([video](https://raw.githubusercontent.com/wazzapsenk/pocket-studio/main/media/tide.mp4)) | Lighting from night to dawn ([video](https://raw.githubusercontent.com/wazzapsenk/pocket-studio/main/media/dawn.mp4)) |

<p align="center">
<img src="https://raw.githubusercontent.com/wazzapsenk/pocket-studio/main/media/puzzle-kitchen.jpg" width="270" alt="Kitchen level of a mobile tidy-up puzzle game">
<img src="https://raw.githubusercontent.com/wazzapsenk/pocket-studio/main/media/puzzle-greenhouse.jpg" width="270" alt="Greenhouse level of the same game">
<br>A mobile puzzle game
</p>

These clips and screenshots come from two other Unity games, made with the private studio this project was extracted from. That setup had more of the
[optional tools](#optional-tools) connected, so your results will depend on what you connect. In the maintainer's experience a playable prototype takes about a day
and a small complete game about three; your scope decides yours.

## Quick start

You need [Claude Code](https://claude.com/claude-code), Python 3 and git. In Claude Code:

```
/plugin marketplace add wazzapsenk/pocket-studio
/plugin install pocket-studio@pocket-studio
```

Or from a terminal, with [uv](https://docs.astral.sh/uv/):

```
uvx pocket-studio install
```

Restart Claude Code and just talk:

> I have a game idea: you are a lighthouse keeper, and the light is running away.

The studio answers in your language, asks one question at a time and recommends an answer. You don't type commands. Say **"where are we?"** to see the status
board and **"what next?"** to continue. When it is time to build, it checks your computer and offers to install what is missing (Unity 6, uv, Git LFS).

## How it works

```
your idea ─► producer ─► brief ─► specialist ─► report + evidence ─► check ─► you decide ─► next step
```

- **Producer**: splits requests into briefs, picks the role, reviews every report against its acceptance list.
- **28 roles**: each is a Claude Code subagent with its own craft rules, tools and limits.
- **Evidence, not claims**: "done" needs a screenshot, video, test run or log. Reports separate `VERIFIED` from `INFERRED`.
- **Fresh critique**: work people will look at is reviewed by a role that did not make it.
- **Safety hook**: in your game projects it asks before a push, a Steam release, a live social post, a paid generation or a command that would wipe the project, and it
  stops specialists from writing git history. Other folders are left alone. It is a seat belt, not a sandbox: it reads commands, so an unusual one can slip past, and in
  Claude Code's auto and bypass modes the questions pass silently.
- **Status board**: `Docs/STATUS.md` becomes a one-page HTML board with progress and previews.
- **Resumable jobs**: eight pipelines (feature, co-op feature, Blender asset, trailer, reel, release, marketing beat, tooling) survive a closed session.

### Roles

| Area | Roles |
|:--|:--|
| Direction | creative-director, game-designer, game-writer |
| Unity | unity-architect, unity-developer, multiplayer-engineer, ui-ux-engineer, performance-engineer |
| Art and sound | 2d-artist, technical-artist, blender-environment-artist, blender-character-artist, audio-designer |
| Quality and release | qa-tester, localization-editor, release-manager, steam-marketing-manager |
| Video | video-producer, short-form-writer, capture-director, motion-designer, video-editor |
| Audience | social-media-manager, community-manager, market-analyst, growth-analyst |
| Tools | tools-engineer, tech-scout |

You can call one directly: *"use pocket-studio:game-designer to review my economy table"*.

## Requirements

| Needed for | What |
|:--|:--|
| Everything | Claude Code, Python 3 (standard library only, no pip packages), git |
| Building games | Unity 6 and [MCP for Unity](https://github.com/CoplayDev/unity-mcp) (free; added to new projects for you, runs through `uv`) |

New projects use Unity's own packages plus MCP for Unity. VContainer, Zenject, UniTask, R3, Steamworks.NET, FishNet, DOTween Pro and Odin are added only if you ask.

### Optional tools

Nothing here is required. A role uses one when it is connected and otherwise takes a free route or tells you what it can't do.
**How good your game looks depends mostly on these**: the [optional tools guide](https://github.com/wazzapsenk/pocket-studio/blob/main/docs/OPTIONAL_TOOLS.md) says which to add first and how.

| Tool | Adds |
|:--|:--|
| [Game UI Database](https://opengame.io/gui) by OpenGame | searchable UI reference for menus, HUDs and inventories. Its MCP comes with the plugin: free, no key. The screens are AI-made concepts inspired by released games, for reference only |
| Blender | 3D models, rigging, animation |
| Codex CLI | concept drawings, a second look at videos |
| Tripo, ElevenLabs, Picsart | paid generation of 3D, voice and images; always asks before spending |
| [SpriteCast](https://github.com/Sunghwan0112/spritecast) | sprites at your game's camera angle (third-party, MIT) |
| After Effects, Premiere Pro, ffmpeg | motion graphics and editing |
| Notion | keeping plans in sync |

### Platform

The setup and new-project steps are written for Windows. Roles, pipelines and the board are plain text and Python, but macOS and Linux are untested. Help is welcome.

## Examples

- [`examples/light-shy`](https://github.com/wazzapsenk/pocket-studio/tree/main/examples/light-shy): **a real game**. The design, the tester's report, the code and the Unity project.
- [`examples/lantern-post`](https://github.com/wazzapsenk/pocket-studio/tree/main/examples/lantern-post): made-up samples of a brief, a report and a status board.
- [`examples/custom-role`](https://github.com/wazzapsenk/pocket-studio/tree/main/examples/custom-role): add your own specialist.
- [`examples/custom-pipeline`](https://github.com/wazzapsenk/pocket-studio/tree/main/examples/custom-pipeline): add your own workflow.

## What it costs

The plugin is free and uses your Claude plan. Light Shy, from the sentence to the painted version, took about 100 minutes and 21 USD at API prices. [Usage and cost](https://github.com/wazzapsenk/pocket-studio/blob/main/docs/USAGE_AND_COST.md) has the
measurements and ways to spend less.

## Your data

Project cards, the registry and settings stay on your computer in `~/.pocket-studio/` (change it with `POCKET_STUDIO_HOME`). This project runs no server and has no telemetry.
Prompts go to Claude as in any Claude Code session, and connected tools receive what you send them.
That includes the bundled Game UI Database, which gets the search words when a role looks for UI references; turn it off under `/mcp`.

Settings in `~/.pocket-studio/config.json`: `repos` (your game projects folder) and `asset_packs` (a folder of packs you own).

## Contributing

Pull requests are welcome, especially new roles, macOS and Linux support, and other engines. See [CONTRIBUTING.md](https://github.com/wazzapsenk/pocket-studio/blob/main/CONTRIBUTING.md). This is a spare-time project, so
reviews can take a while.

## License

[MIT](https://github.com/wazzapsenk/pocket-studio/blob/main/LICENSE) for the code and text. The game footage in `media/` belongs to its creator. Not affiliated with Anthropic or Unity.
