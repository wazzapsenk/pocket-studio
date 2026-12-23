---
name: sprites
description: >-
  The Pocket Studio way to run the optional third-party SpriteCast plugin (game sprites at the game's exact
  camera angle: props, 8-direction walking characters, sitting, pixel art). Load it together with
  `spritecast:spritecast` whenever sprites are made with it: every script runs through an adapter so Codex draws on
  the user's ChatGPT plan (no OpenAI API key, no API charge), the 3D model comes from the Tripo MCP or the
  tripo3d.ai website, and characters are rigged for free (Blender + Mixamo).
---

# Sprites with SpriteCast (studio mode)

**Optional.** SpriteCast is a third-party plugin (MIT) the user may install: `/plugin install spritecast@pocket-studio`.
It also needs the Codex CLI signed in with a ChatGPT plan and Blender; walking characters also need a Tripo account
(credits) and a free Adobe account for Mixamo. Any of these missing → say so in one line and take the fallback in
`pocket-studio:assets` (`route-2d-sprite.md`): owned or free 2D packs at the same angle, or a model from a free library
or Blender, rendered in Blender at the game's camera angle.

Follow the `spritecast:spritecast` skill for the craft (specs, guides, looking at every render, the steps).
This skill changes only **how scripts run** and **where the 3D comes from**.

## 1. Run every SpriteCast script through the adapter

Wherever SpriteCast says `python ${CLAUDE_SKILL_DIR}/scripts/<script>.py <args>`, run instead:

```
python ${CLAUDE_SKILL_DIR}/../../scripts/spritecast_adapter.py <script>.py <args>
```

(The adapter lives in this plugin's `scripts/`; it finds the installed SpriteCast scripts by name.)

- Drawing (`isoprop.py draw`, `charpipe.py turnaround|draw|redraw|sit`, `pixelart.py`, `proppixel.py`) is done by
  `codex exec` with its image tool on the user's ChatGPT login. The `$` estimates SpriteCast prints are the API
  price, **not charged**; `--yes` is fine for drawing. A drawing takes ~1 min; at most 2 run at once
  (`POCKET_STUDIO_CODEX_PARALLEL`).
- Needs `codex login status` → "Logged in using ChatGPT". If not, stop and tell the user; never ask for or set an
  `OPENAI_API_KEY`. Any other OpenAI API call is refused by the adapter on purpose.
- Setup check: `python ${CLAUDE_SKILL_DIR}/../../scripts/spritecast_adapter.py doctor.py` (the OPENAI line shows OK: that is
  the adapter's placeholder).

## 2. Tripo: the MCP when connected, the website otherwise

Tripo MCP connected (tools `mcp__tripo__tripo_*`, `tripo_list_model_tasks` answers): use it with skill
`tripo-studio-mcp`; same credit gate as below. Its export is a GLB, the same input `ADAPTER tripo-rig` takes. No MCP:
the website steps below are the route.

Website route (no MCP): never run the steps that call the Tripo API (`charpipe.py 3d|model|rig`, `isoprop.py model`) - there is no
`TRIPO_API_KEY`. Do the same work on **tripo3d.ai** in the browser where the user is signed in (the built-in
browser, or Claude in Chrome when the user asks). Never type the user's password; if signed out, ask them to sign in.

**Credits are spent there: before each generation, rig or animation, tell the user the credits the site shows (MCP: state the estimated credits)
and wait for their yes, unless the calls are inside an approved `pocket-studio:assets` plan (batch recorded with
`studio batch approve`).** Ask once, at the start of the route, for the downloads it needs (the model GLB, the Mixamo
clips); after that don't ask per file. The browser pane opens a Windows "Save As" for every download - the user
clicks Save; files land in Downloads, move them into the work folder.

Work folder: the game repo's git-ignored output folder (e.g. `outputs/spritecast/<char>/`), never `Assets/` until the
finished sprites go in. Tools below: `ADAPTER` = `${CLAUDE_SKILL_DIR}/../../scripts/spritecast_adapter.py`,
`BLENDER_STEPS` = `${CLAUDE_SKILL_DIR}/../../scripts/spritecast_blender.py` (run with
`blender -b -P BLENDER_STEPS -- ...`; find Blender with `where blender` / `which blender` or in
`~/.pocket-studio/registry/integrations.json`, written by `studio doctor`),
`SERVE` = `${CLAUDE_SKILL_DIR}/../../scripts/serve_uploads.py`.

### A walking character
1. **The design picture decides everything.** It must be front-facing, standing straight, arms down, hands empty.
   A posed or armed illustration: have Codex redraw it neutral first (`spritecast_adapter.codex_draw` with the original as
   image 1). Hands, feet and mouth that 3D reads badly (thin spread fingers, feet the colour of the legs, big lips) are
   fixed **in the design picture** ("redraw image 1 exactly, changing only ...") - `notes` in the spec do not reach the
   turnaround. Show the design to the user before going on.
2. `ADAPTER charpipe.py turnaround CHAR.json --yes` (Codex, free) → `<char>/turnaround/front.png`, `side.png` (right),
   `left.png`, `back.png`. Look at them; redraw (`--again`) until both sides match and nothing hangs over the arms.
3. **Tripo model** (studio.tripo3d.ai → 3D Workspace → Generate → the multi-view tab): start `SERVE <char>/turnaround`
   in the background and put the four files into the page's file inputs labelled Front / Left / Right (= `side.png`) /
   Back with a page script (`fetch` from the server → `DataTransfer` → `input.files` → `change`). Turn **8K Texture
   off** (55 instead of 65 credits; sprites don't need it), say the cost, wait for the yes, Generate (~3 min).
   To look at the result at full size: POST the viewer canvas' `toDataURL()` (inside `requestAnimationFrame`) to SERVE.
4. **Rig - the free route** (Tripo's own Auto Rig refuses its multi-view models: "Polygon Limit Exceeded" at ~1.9 M
   faces; its Retopo is 40 + rig 20 credits - offer it as the paid alternative):
   a. Export from Tripo as **GLB**, 2k texture (no credits) → `<char>/tripo/model.glb`.
   b. `blender -b -P BLENDER_STEPS -- prep <char>/tripo/model.glb <char>/tripo` → welded and decimated to 40k triangles,
      `preview.png` (look at it) and `mixamo.zip` (OBJ scaled to centimetres - a 1-unit model makes Mixamo fail with
      "Unknown error while generating motion").
   c. mixamo.com (user signed in) → Upload Character. **The user drags `mixamo.zip` in** - Mixamo's CSP blocks every
      scripted upload (fetch, iframe and popup were all tried). Set the pane to 800x1100 so the whole body is in view,
      press Next on Orient, drag the markers (chin under the mouth, wrists, elbows, knees, groin at the crotch; Use
      Symmetry on), pick **No Fingers** for mitten hands, Next, look at the review, Next.
   d. Animations tab: search through the URL (`#/?page=1&query=female%20walk&type=Motion%2CMotionPack`), pick
      **Female Walk**, tick **In Place**, Download (FBX Binary, With Skin, 30 fps, no reduction); then **Breathing
      Idle**, same settings. Don't call Mixamo's API with the page's token - use the page.
   e. `blender -b -P BLENDER_STEPS -- merge walk.fbx idle.fbx <char>/tripo/mixamo/texture.png <char>/mixamo/rigged.glb`
      → one GLB with clips `walk` and `idle` and the colour map back on. It prints each clip's length: put the walk's in
      the spec, `"walk": {"clip": "walk", "t0": 0, "t1": <length>}`, `"idle": {"clip": "idle", "t": 0}`.
5. `ADAPTER tripo-rig CHAR.json <char>/mixamo/rigged.glb` → `<char>/rig/rig.glb` (facing, `mixamorig:` names, hips,
   feet - the same fixes SpriteCast makes to its own Tripo rig; it works for Mixamo rigs too). Wrong clip names:
   `--clips "<their walk>=walk,<their idle>=idle"`.
6. Go on with SpriteCast through the adapter: `charpipe.py render CHAR.json` (free) - look at walk-south-*, walk-east-*
   - then `draw` (Codex, ~18 sheets, 10-15 min), `finish`, `preview`. Extra actions: download them from Mixamo the same
   way and add each with SpriteCast's `addclip.py` (no credits).

Typical cost: about 55 Tripo credits per model generation (plan for two: a first design with thin hands often needs a
redo); everything else is free.

An animal: Tripo multi-view to 3D only (no rig); save the GLB and give it as `"model_glb"` in the spec.

### A detailed prop model (optional - block guides need no Tripo)
Tripo text-to-3D from the spec's description; download the GLB to `<spec folder>/<name>/tripo.glb`; in the spec keep
the blocks as `"blocks_draft"` and add `"model": {"glb": "<name>/tripo.glb", "size": [W, D, H], "yaw": 0}` with the
blocks' real size in metres. Then `isoprop.py yaws`, set the yaw, `render` and go on as usual.

## 3. Studio rules that still apply

- Sprites are image files in the game project (`sprite.png`, `shadow.png`, `sprite.json` anchor) imported as sprites
  - not drawn at runtime (studio-protocol §5). Import settings, atlases and pixel-perfect setup: technical-artist.
- The style picture comes from the game's art direction (creative-director); don't invent a style.
- SpriteCast is third-party code pinned to one commit in the pocket-studio marketplace. A newer SpriteCast feature you need goes
  under *Follow-ups* ("spritecast: bump pin to <sha> for <feature>"); whoever bumps it re-runs
  `tests/test_spritecast_adapter.py` in the pocket-studio repo and one prop end to end.
