# Route: a 3D character or creature, rig and animation

**When**: a character, creature or anything that deforms (a bobble-head, a desk toy with a rig) and its clips, in
a 3D game. A character the game shows as 2D sprites (a top-down or isometric 2D game) → `route-2d-sprite.md`
(SpriteCast makes the 3D model only as a render source).

**Inputs**: the art direction's character section, camera and gameplay distance, height in metres, the clip list
(name, loop or one-shot, in place or root motion), Humanoid or Generic and the triangle/bone budget from the
technical-artist, whether a face must animate.

## Model ladder

1. **Owned packs** with characters (and their clips): verdict table (pack | verdict | why).
2. **Free**: Mixamo's own characters (free, mixamo.com) only if the art direction fits them (rarely);
   `blender` MCP `search_assets` for rigged models, license recorded.
3. **Generate (Tripo)**: first the plan (`gates-and-records.md`) with every paid step of model, rig and clips;
   the design picture is its first approval point.
   a. **Design picture** (free): Codex `draw` (`tool-ladder.md`): front-facing, standing straight, arms slightly
      away from the body, hands empty and open, feet apart, plain background, the art direction's style. Fix
      hands, feet and mouth **in the picture** ("redraw image 1 exactly, changing only ..."), not in notes.
      **The user approves it.**
   b. Optional turnaround for a better model: front/left/right/back drawn by Codex from the approved design
      (SpriteCast's `charpipe.py turnaround` through the adapter does this, see `pocket-studio:sprites`).
   c. **Model** (credits, inside the plan): MCP `tripo_image_to_model` (one picture) or
      `tripo_multiview_to_model` (turnaround), poll `tripo_get_model_task`, preview, `tripo_export_model` as GLB.
      Website: the "A walking character" steps of `pocket-studio:sprites` (multi-view tab, 8K texture off).
4. **Hand-build**: `blender-workflow-recipes` recipe 3 with `blender-sculpting`, `blender-retopology-uv`.

## Rig ladder

1. **Mixamo auto-rig (free)**: Blender prep (weld, decimate to ~40k triangles, centimetre-scaled OBJ zip)
   with the sprites skill's `spritecast_blender.py prep`, then mixamo.com Upload Character: **the user drags the
   zip in** (the page blocks scripted uploads), markers placed by you, "No Fingers" for mitten hands. Exact clicks:
   `pocket-studio:sprites`, "A walking character" step 4.
2. **Rigify in Blender** (free, more control, face rigs): `blender-character-rigging`, recipe 3 steps 4-6
   (`rigify_build.py`, `bind_mesh.py`, `stress_poses.py`, game skeleton, `rig_check.py --profile unity`).
3. **Tripo** `tripo_rig_model` (credits). Dense generated meshes (multi-view models ~1.9 M faces) are refused:
   retopo first or use rung 1.

Gate for every rig: stress poses looked at (elbows, knees, shoulders don't collapse), weights fixed.

## Animation ladder

Stop at the first rung that gives the clip in the art direction's motion style.
1. **Clips from an owned pack**: retarget in Unity (Humanoid) or in Blender (`blender-animation`, mocap/Mixamo
   retargeting with its bone map).
2. **Mixamo clips (free)** on the Mixamo-rigged character: search by URL, "In Place" for locomotion, FBX Binary,
   With Skin, 30 fps, no keyframe reduction. Ask once at the start for all the downloads the route needs.
3. **Tripo** `tripo_retarget_model` (preset motions, `tripo_list_motion_presets`) or `tripo_text_to_motion`
   (credits, gate `tripo`, inside the plan).
4. **Video mocap** (only if the user has a tool for it on this computer; see `tool-ladder.md`): a
   locked-camera video the user filmed or generated, T-pose at both ends → FK animation on the character's rig,
   compared side by side with the video before it is kept. Never someone else's footage.
5. **Hand-keyed in Blender**: `blender-animation` for the keys, loops and per-clip export, `game-dev-animation`
   for timing and the 12 principles.

Every clip: cycles pass `loop_check.py --fix`; the clip is judged **in motion** (short video and GIF, protocol §7),
never from a still. Show the GIF to the user.

## Blender finish and export

Cleanup (`blender-workflow-recipes` recipe 5) before rigging, real height, facing -Y, feet on z=0;
`blender-asset-qa` on the mesh (`--profile game`) and the skin weights; bake clips onto the game skeleton
(`bake_action.py`); export with `blender-export-pipelines` `export_asset.py --preset unity_skeletal` → FBX into
`Assets/_Game/Characters/<Name>/`. Gate: the export summary shows the skin and every clip. Then `unity-finish.md`
(rig type, clip loop flags, an Animator Controller asset).

## Approval points

The plan with credits → design picture → the first model alone → the rig in stress poses → each clip as a GIF →
the character moving in Unity.

## Done

In Unity, in the target scene or `TestLevel`, from the gameplay camera: the character stands at the right scale
and its clips play (screenshot plus short video/GIF); QA passed; provenance rows; report. Otherwise "Unity check
pending".
