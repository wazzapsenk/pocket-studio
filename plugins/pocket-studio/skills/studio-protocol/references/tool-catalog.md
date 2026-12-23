# Studio tool catalog (reference for studio-protocol §2)

**Rule: when a tool below covers the job and is available, you must use it.** Don't write a
parallel script, don't hand-do what it automates. If it lacks a feature, report it under
*Follow-ups* instead of bypassing it.

**Required**: Claude Code, Python 3, git, Unity 6 and MCP for Unity (UnityMCP). **Everything else here is optional**:
if it is installed or connected, use it; else say so in one line and take the free fallback.

### Studio tools

| Tool | Where | Used for | Roles |
|:--|:--|:--|:--|
| **pocket-studio** (this plugin) | the plugin; the user's data in `~/.pocket-studio/` (or `POCKET_STUDIO_HOME`) | roles, producer, this protocol; `studio` CLI: `scan` (registry), `doctor` (integrations), `lint`, `job` (file-based pipelines), `validate` (reports), `rules install`, `batch` (approvals for paid generation) | all |
| **studio new-project** | this plugin | bootstrap a new Unity game project: `studio new-project sources` (owned packs), `plan --answers <file> [--parent DIR]`, `run --answers <file> [--parent DIR] [--skip steps]`; driven by skill `pocket-studio:new-unity-project`; first call `plan` | owner via skill, tools-engineer |
| **assets** skill (`pocket-studio:assets`) | this plugin | **visual asset work goes through `pocket-studio:assets`**: 3D and 2D, intake → cheapest good source → checked Unity prefab; routes to the tools below and `sprites` | creative-director, technical-artist, ui-ux-engineer, Blender roles, 2d-artist |
| **`studio av-check <file>`** (`--ask "question"`, `--start/--end` seconds, `--frames`, `--out notes.md`); optional | this plugin; needs `codex` signed in with ChatGPT, the Codex desktop app's `node_repl` tool (it plays the sound to the model) and ffmpeg | a second pair of eyes and **ears** for a video or sound file: speech, music, SFX, mix, sync, debug text or cursor on screen. ffmpeg cuts frames and sound and measures cue times, Astra reviews through Codex; up to 3 minutes per run, no API charge (ChatGPT plan limits). Exit 3 = a part failed or was not heard. Unreleased material: protocol §7. Fallback: measure with ffmpeg, a person listens | video-editor, audio-designer, capture-director, video-producer, qa-tester |
| **SpriteCast** plugin (optional, third-party, MIT, pinned in this marketplace) | `spritecast@pocket-studio` | game sprites at the game's camera angle: props, 8-direction walking characters, sitting, pixel art. **Always through `pocket-studio:sprites`**: drawing by Codex (ChatGPT plan, no API key), Tripo through its MCP, the website otherwise (paid: see protocol §4 Money, studio batch or a yes quoted in the brief). Fallback: renders from Blender at the game's angle, or owned/free 2D packs | technical-artist, creative-director (style picture), 2d-artist |
| **pixel-plugin** (optional; Aseprite, `mcp__aseprite__*`) | installed plugin / skill | hand-pixelled small sprites, tiles, frame animation; check: Aseprite installed | creative-director, 2d-artist |
| **pixelfx** (optional; skill `pixelfx:pixelfx`) | installed plugin / skill | pixel-art effects and sprite animations, 244 ready effects, sprite-sheet export; check: `node --version` ≥ 18 | technical-artist, 2d-artist |

### Jobs without a dedicated tool

| Job | How | Roles |
|:--|:--|:--|
| **Video** (trailer, devlog, reel, social promo) | write the motion and style direction in the project's `Docs/` first (house style, pacing, type, what to avoid); graphics in After Effects and montage in Premiere when their MCPs are connected, else ffmpeg and Python-rendered frames; capture with Unity Recorder or the project's own capture tool | video-producer, short-form-writer, capture-director, motion-designer, video-editor |
| **Steam store and Steamworks** | drafts of store text, tags, achievements, localization and event posts as files in `Docs/`; the owner enters and publishes them on the Steamworks partner site. Research from public store pages, reviews and announcements | release-manager, steam-marketing-manager, localization-editor, market-analyst, community-manager |
| **Steam builds** | Unity build (UnityMCP or Unity CLI), app/depot VDF files per environment (Demo/Playtest/Prod), `steamcmd` with a preview (dry-run) build first; the owner signs in, uploads and sets a branch live | release-manager |
| **Game and market teardown** | public store pages, trailers, reviews and videos; for a build the user has, its files read-only (engine version, packages, asset names, settings). For learning only: never copy code or assets | market-analyst, creative-director |

### MCP servers, CLIs and plugins

| Tool | What it drives | First call | Roles |
|:--|:--|:--|:--|
| **UnityMCP** (CoplayDev MCP for Unity, per-project; **required**) | Unity Editor: scenes, GameObjects, scripts, tests, console, screenshots, profiler | `mcpforunity://instances` → `set_active_instance`; skill `unity-mcp-skill` if installed | Unity roles (developer, architect, multiplayer, UI, performance, tech art, audio), blender-environment-artist (scene assembly), QA, capture-director |
| **Unity CLI** (`unity`) | fallback when UnityMCP is not connected: editor commands, `unity eval`, builds, tests | skill `unity:unity-cli` if installed, else `unity --help` | Unity roles, QA, release |
| **Game UI Database** (MCP `opengame-gui`, by OpenGame; comes with this plugin, free, no key; optional) | UI reference by screen type, style, genre or the game that inspired it: 15,000+ screens in complete sets, plus short clips. The screens and clips are **AI-generated concepts inspired by released games**, not screenshots of those games: use them for layout, hierarchy and mood, never as proof of how a real game does it. Reference only: don't trace or ship them. Fallback: public store pages and trailers of comparable games | `list_types` for the filter values, then `search_screens` or `search_sets` → `get_set`; look with `get_screen` before recommending | ui-ux-engineer, creative-director, 2d-artist, game-designer |
| **blender** (mcp-for-blender) | live Blender: `execute_blender_code`, `look`, `get_scene_info`, assets, `generate_3d` (credits) | `get_addon_status`, `get_scene_info`; skill `blender-core` | blender-environment-artist, blender-character-artist, technical-artist |
| **Blender's own MCP** (`mcp__Blender__*`) | live Blender inspection and screenshots: `get_objects_summary`, `execute_blender_code`, `get_screenshot_of_window_as_image`, `render_viewport_to_path`; fallback when `blender` is not connected | `get_objects_summary` | Blender roles, technical-artist |
| **Blender headless** (free; Blender installed) | batch bpy jobs: `studio blender <script.py> [--blend file.blend] [--prefs] [-- args]` — finds Blender, runs it in the background, prints the script's output, exit code 1 if the script failed. Factory startup by default (`--prefs` to use your add-ons). No paths to remember | a one-line script that prints `bpy.app.version_string` | Blender roles, technical-artist, tools-engineer |
| **blender-agent-skills** plugin | Blender recipes, QA gate, export, animation skills (`blender-workflow-recipes` first, `blender-asset-qa`, `blender-export-pipelines`) | skill list | Blender roles, technical-artist |
| **after-effects** | AE comps, scripts, effects, expressions; fallback: Python-rendered frames + ffmpeg | `get-help` | motion-designer |
| **premiere-pro** (tools may be `mcp__premiere-pro__*` or `mcp__MCP_for_Adobe_Premiere_Pro__*`) | Premiere projects, timelines, markers, captions, export, QC; fallback: ffmpeg cut lists | `get_capabilities`, `verify_premiere_connection` | video-editor |
| **ffmpeg** (free) | cuts, captions, loudness, frame strips, GIFs, spec checks (`ffprobe`) | `ffmpeg -version` | video roles, audio-designer, QA |
| **Notion** (claude.ai connector, tool names contain `notion-`) | GDDs, plans, open-decision databases, only for projects that use Notion; fallback: `Docs/` files | `notion-search` / `notion-fetch` | designer, producer, project notion-sync |
| **Tripo MCP** (Tripo Studio on the user's account, tools `mcp__tripo__tripo_*`) | 3D models from text/image, texture, rig, export; paid: see protocol §4 Money (studio batch or a yes quoted in the brief); fallback: free libraries, hand-build in Blender | `tripo_list_model_tasks`; skill `tripo-studio-mcp` | blender-environment-artist, blender-character-artist, technical-artist |
| **ElevenLabs** (claude.ai connector, tools `creative_*`) | speech, voice design, transcription, image, video; paid: see protocol §4 Money (studio batch or a yes quoted in the brief); fallback: local TTS below | `creative_list_voices` | audio-designer, video-producer, video-editor |
| **Local TTS** (e.g. Chatterbox or Kokoro; free) | voice-over and placeholder speech without credits | check that it is installed | audio-designer, video-producer, video-editor |
| **playwright** / built-in browser | web pages, store previews, responsive and a11y checks | — | web-designer, web-engineer, seo-specialist, release, market |
| **Lighthouse** (`npx lighthouse`, downloads on first use) | lab performance/SEO/a11y scores | — | web-engineer, seo-specialist |
| **gh** CLI | repos, Actions, PRs, releases (push/release need the owner's yes) | `gh auth status` | devops-engineer, tools-engineer, tech-scout |
| **claude-seo** plugin (`seo-*` skills and agents) | technical SEO, schema, sitemap, hreflang, content briefs | enable first; fallback `marketing:seo-audit`, or a manual audit from the served HTML | seo-specialist, content-strategist |
| **Google Search Console + PageSpeed/CrUX** (claude-seo `seo-google`; the user connects their own properties and credentials) | real clicks/impressions/queries, URL inspection, sitemaps, field CWV for the user's sites; fallback: exports the user downloads | `/seo google ...` | seo-specialist, content-strategist, growth-analyst, web-engineer |
| **Codex CLI** (`codex`, npm, ChatGPT login; `codex exec`, as the sprites skill uses it) | drawing and image concepts, code and tool tasks on the ChatGPT plan, no API key; fallback: ComfyUI, owned/free packs | `codex --version` | creative-director, technical-artist, tools-engineer, 2d-artist |
| **picsart** | paid image/video generation: see protocol §4 Money (studio batch or a yes quoted in the brief) | `picsart_balance` | video, creative |
| **ComfyUI** (MCP server `comfyui` from the `comfyui-mcp` package; local, needs ComfyUI running) | local free image/video generation | — | video, creative, audio, 2d-artist |

A tool that is not connected → say so in the report and use the listed fallback;
never pretend the step ran.

**Versions**: active projects' tools (UnityMCP, Unity, packages) stay on the latest
version; don't pin or "align" versions unless the project says so. When you notice a tool's newer version adds a
capability (new MCP tool, new action, removed limitation), report it under *Follow-ups* as
"agent update: <tool> <version> adds <capability>" so the roles can be updated.
