# Tool ladder: which tool, when, and what if it is missing

Check availability at the start of every asset request (step 2) and again before a step that needs a tool. An MCP
is available only if its tools are in this session **and** its first call answers. Only Unity 6 and
UnityMCP are required; every other row is optional. The MCP prefix can differ per computer (match the tool part).

`ADAPTER` = `${CLAUDE_SKILL_DIR}/../../scripts/spritecast_adapter.py` (this plugin's scripts folder).
`<work>` = a git-ignored work folder in the game repo, `outputs/assets/<slug>/` (add `outputs/` to `.gitignore`
if it is missing). Candidates and downloads stay there; only approved files move into the repo: concept images to
`Docs/Art/Concepts/`, Blender sources to the art-source folder, finished assets to `Assets/_Game/...`.

| Tool | When | How to check it is available | Cost | Fallback |
|:--|:--|:--|:--|:--|
| **Owned packs** (`studio new-project sources`) | always first: rung 1 for every asset | run it; it prints the packs (Asset Store cache + the folder in `POCKET_STUDIO_ASSET_PACKS`, if set) as JSON, `[]` = none. Also look at what the project already imported in `Assets/` | free (owned packs need no license check, protocol §4) | free libraries |
| **`blender` MCP** (mcp-for-blender): `search_assets`, `import_asset`, `generate_3d`, `execute_blender_code`, `look` | rung 2 (Poly Haven CC0, Poly Pizza, Sketchfab); live Blender work; `generate_3d` for a one-off model when Tripo is missing | tools `mcp__blender__*` present and `get_addon_status` answers (Blender open with the add-on), then `get_scene_info` | search/import free (Sketchfab: per-model license, record it); `generate_3d` **may cost a credit** (gate `generate_3d`) | Blender's own MCP, then headless Blender |
| **Blender's own MCP** (`mcp__Blender__*`: `get_objects_summary`, `execute_blender_code`, `get_screenshot_of_window_as_image`, `render_viewport_to_path`) | live Blender inspection and screenshots when the `blender` MCP is not connected | `get_objects_summary` answers | free | headless Blender |
| **Headless Blender** (`studio blender <script.py> [--blend F.blend] [-- args]`) | batch bpy jobs, the `blender-agent-skills` scripts, cleanup and export without a live Blender | run `studio blender` on a one-line script (`import bpy; print(bpy.app.version_string)`); "blender not found" = not installed | free | install Blender (below), else a route without Blender (owned packs as they are, 2D) |
| **`blender-agent-skills`** (`blender-workflow-recipes` first, then `blender-asset-qa`, `blender-export-pipelines`, `blender-animation`, `blender-environment-kits`, `blender-character-rigging`, ...) | every Blender step: recipes, cleanup, QA gate, export | the skills are in the skill list; scripts run live (MCP) or headless as `blender-core` says | free | your own small bpy scripts (`studio blender`), doing the same checks by hand before export: real size, applied transforms, normals, loose or overlapping parts, UVs, triangle count, a look from several angles; say in the report that the gate was done by hand |
| **Tripo MCP** (skill `tripo-studio-mcp`; tools `mcp__tripo__tripo_*`: `tripo_image_to_model`, `tripo_multiview_to_model`, `tripo_text_to_model`, `tripo_rig_model`, `tripo_retarget_model`, `tripo_text_to_motion`, `tripo_export_model`, `tripo_get_model_task`) | rung 3 for 3D: image-to-3D from an approved concept; rig/motion | tools present and `tripo_list_model_tasks` answers | the user's Tripo **credits** per call (gate `tripo`); reference prices in `tripo-studio-mcp` `references/credit-rules.md`, always labelled "estimate". No balance tool | **tripo3d.ai website** in the browser (same account; the user signs in on the page), then `generate_3d`, then hand-build |
| **Codex drawing** (`codex` CLI on a ChatGPT plan): `python ADAPTER draw OUT.png "prompt" [ref images...] [--size 1024x1024]` | concept images for Tripo, icons, portraits, UI art, style frames, painted textures | `codex login status` → "Logged in using ChatGPT", and `python -c "import PIL"` works (else offer `python -m pip install --user pillow`, free) | free (ChatGPT plan, no API key, never set `OPENAI_API_KEY`); ~1 min per image | ComfyUI, then owned/free 2D packs, then simple vector art (route-2d-art) |
| **`pocket-studio:sprites`** + `spritecast:spritecast` | 2D sprites at the game's exact camera angle: props, 8-direction characters, sitting, pixel-art sprites | SpriteCast installed (third-party plugin `spritecast@pocket-studio`): `python ADAPTER doctor.py`; needs Codex and Blender; characters need Tripo | free except Tripo credits | route-2d-art for flat art; a 3D route if the game can take 3D |
| **ComfyUI** (`comfy` plugin, MCP server `comfyui`, run from the `comfyui-mcp` npx package; skills `comfyui-core`, `prompt-engineering`, `ai-toolkit-trainer`; command `gen`) | bulk 2D variants, a trained style (LoRA), when Codex is missing | the comfy MCP tools are in the session (e.g. `list_local_models` answers) and a local ComfyUI runs | free, local; needs a strong GPU | Codex drawing |
| **`pixel-plugin`** (Aseprite through `mcp__aseprite__*`; skills `pixel-art-creator`, `pixel-art-animator`, `pixel-art-exporter`, `pixel-art-professional`) | hand-pixelled small sprites, tiles, frame animation | plugin enabled, Aseprite installed, `mcp__aseprite__*` tools present | free plugin, but **Aseprite is a paid app**: never buy it (no extra spending) | `pixelfx`, SpriteCast `pixelart.py` / `proppixel.py` |
| **`pixelfx`** (skill `pixelfx:pixelfx`) | pixel-art effects and sprite animations: 244 ready effects, recolour, sprite-sheet export for Unity | the skill is listed and `node --version` ≥ 18 | free | `pixel-plugin`, or Unity particles by the technical-artist |
| **Mixamo** (mixamo.com in the browser) | free auto-rig and animation clips for humanoids | the page opens and the user is signed in (free Adobe account; they sign in on the page) | free | Tripo rig (credits), Rigify in Blender (`blender-character-rigging`) |
| **Video mocap** (any local tool the user has that turns a video into animation) | animation from a locked-camera video (filmed by the user or generated) onto the character's rig | the user names the tool and it runs on this computer (most need a strong GPU); follow its own README | free if local | hand-keyed animation (`blender-animation`) |
| **UnityMCP** (`mcpforunity://instances` → `set_active_instance`; `manage_asset`, `manage_prefabs`, `manage_material`, `manage_scene`, `manage_camera`) / **Unity CLI** (`unity:unity-cli`) | import, prefabs, materials, the screenshot at gameplay distance | the instance list shows this project; else `unity` CLI answers | free | none: the asset stays "Unity check pending" |
| **ProBuilder** (unityMCP `manage_probuilder`: `create_shape`, `create_poly_shape`, `extrude_faces`, `get_mesh_info`) | greybox of a layout that is not play-tested yet, at real scale, before the Blender kit (`route-environment-kit.md`) | `com.unity.probuilder` is in the project's `Packages/manifest.json`, the `probuilder` tool group is on (`manage_tools(action="list_groups")`, else `activate` it) and `manage_probuilder` is in the session. Package missing: adding it is free but changes the project, so ask first | free | Blender blockout |

## Missing tools on a computer that has only Unity and Claude

Expect missing tools. For each route that needs one, tell the user in plain words what the tool is for, then:

- **Free, no account** (Blender, Node for `pixelfx`, Pillow): only the main session installs. A studio subagent
  never installs anything: it lists the install under *Needs approval* and the main session asks the user. The
  main session offers to install it, and only after a yes runs e.g. (Windows; elsewhere the
  system's package manager)
  `winget install --id BlenderFoundation.Blender -e --silent --accept-package-agreements --accept-source-agreements`
  (`studio blender` finds it in the default install folder). Message: "This needs Blender, a free 3D program that
  isn't on this computer yet. Shall I install it? It takes a few minutes; if Windows asks for permission, say
  Yes." Live Blender MCPs need an add-on set up in Blender: the headless route works without it,
  so prefer that over asking the user to install add-ons.
- **Needs an account the user may not have** (Tripo membership, a ChatGPT plan for Codex, an Adobe account for
  Mixamo): never create one for them. Name it and offer the free alternative: "This way needs a Tripo account,
  and none is connected here. Shall we find a model in a free library and adapt it, or build it from scratch in
  Blender?" If they have the account, they sign in on the page the tool opens.
- **Paid app** (Aseprite): never buy; take the next rung.
- **Can't be installed here** (no GPU for ComfyUI or mocap): skip that rung, take the next one.
