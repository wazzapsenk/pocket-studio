# Pocket Studio

A whole game studio inside Claude Code. Write your game idea in one sentence. A producer turns it into a plan, hands each piece to the right specialist
out of 28, checks the evidence, and shows you where the game stands.

## Use it

Just talk: "I have a game idea: ...", "where are we?", "what next?". You can also call one specialist, for example "use pocket-studio:game-designer to review
my economy table".

## What it adds

- **5 skills**: the producer, the shared studio rules, a new Unity project flow, a visual asset flow and an optional sprite flow.
- **28 agents** for direction, Unity, art, sound, QA, release, video, marketing and tools.
- **2 hooks**, both local Python scripts. In game projects, one asks before a push, a Steam release, a live social post, a paid generation or a
  command that would wipe the project, and stops the specialists from writing git history. The other adds a short note at session start so game requests reach
  the producer. Both stay silent in other folders.
- **1 MCP server**: OpenGame's [Game UI Database](https://opengame.io/gui), a free remote service. It receives the search words when a role looks for UI
  references. Its screens are AI-made concepts inspired by released games.
- **A `studio` command** (Python 3, standard library only) that the agents run for jobs, the status board and project setup.

## Data

Settings and project cards stay in `~/.pocket-studio/` on your computer. There is no telemetry. When you ask for a new Unity project, the setup step can install
missing tools (Unity, uv, Git LFS) with your approval, and adds Unity packages from Unity and GitHub.

Unity projects need Unity 6 and MCP for Unity. The setup steps are written for Windows. Source, examples and issues: https://github.com/wazzapsenk/pocket-studio
