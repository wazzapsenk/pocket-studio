# Optional tools

Pocket Studio works without any of these. Add one when you need it, then restart Claude Code.

Type the commands inside Claude Code. Third-party projects have their own licenses and prices; read them before you install.

## If you want better art, start here

What your game looks like depends more on this page than on anything else. The clips in the README were made with Blender, Codex and Tripo connected.

| Step | Tool | Cost | How |
|:--|:--|:--|:--|
| 1 | **Blender** and [MCP for Blender](https://github.com/ahujasid/mcp-for-blender) | free | install [Blender](https://www.blender.org/download/), then `/plugin marketplace add ahujasid/mcp-for-blender` and `/plugin install mcp-for-blender@mcp-for-blender`; follow its README for the Blender add-on |
| 2 | [Blender skills](https://github.com/EL4CTEO/blender-skills) (modeling, rigging, export, quality checks) | free | `/plugin marketplace add EL4CTEO/blender-skills`, `/plugin install blender-agent-skills@blender-agent-skills` |
| 3 | **Codex CLI** (concept drawings) | needs a ChatGPT plan | `npm install -g @openai/codex`, then run `codex` once and sign in |
| 4 | **Tripo** (3D models from a picture) | paid credits, always asks first | connect Tripo's MCP to your account from their site |

Steps 1 and 2 are free and make the biggest difference for a 3D game.

## 2D games

| Tool | For | How |
|:--|:--|:--|
| [pixelfx](https://github.com/patch-gg/pixelfx) | pixel-art effects | `/plugin marketplace add patch-gg/pixelfx`, `/plugin install pixelfx@pixelfx`; needs Node.js 18+ |
| [pixel-plugin](https://github.com/willibrandon/pixel-plugin) | hand-made pixel art | needs Aseprite (paid); `/plugin marketplace add willibrandon/pixel-plugin`, `/plugin install pixel-plugin@pixel-plugin` |
| [SpriteCast](https://github.com/Sunghwan0112/spritecast) | sprites at your game's exact camera angle | `/plugin install spritecast@pocket-studio`; also needs Codex, Tripo and Blender |

## Sound and video

| Tool | For | How |
|:--|:--|:--|
| ffmpeg | cutting clips, loudness, GIFs | free; `winget install Gyan.FFmpeg` in a terminal |
| ElevenLabs | voices, sound effects | paid credits, always asks first; add it as a connector on claude.ai |
| After Effects, Premiere Pro | motion graphics, editing | need Adobe subscriptions and a community MCP server; without them the video roles use ffmpeg |

## Skills with a name like `unity:ui`

These come from Unity's own plugin, which is free: `/plugin install unity@claude-plugins-official`. Other names marked "if installed" are shortcuts too.
Without them a role follows its own rules and the official documentation.
