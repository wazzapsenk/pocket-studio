# Unity finish: import, prefab, the screenshot that makes it done

Who: the technical-artist owns import rules and 2D in Unity; for one small asset the session or the artist role
does it. One role drives a Unity Editor at a time (protocol §6). The project's folders (from `studio new-project`):
`Assets/_Game/Models`, `Characters`, `Objects`, `FX`, `UI`, `MaterialLibrary`, `_Levels/TestLevel.unity`. A project
with other folders: follow what it already uses. Dressing a whole room or level from finished prefabs →
`route-scene-assembly.md`.

## Connect

`mcpforunity://instances` → this project's `Name@hash`, passed as `unity_instance` on every call (skill `unity-mcp-skill` if installed; a session pin drifts when two Editors are open). UnityMCP
not connected → Unity CLI (`unity:unity-cli`). Unity closed, compiling, in Play mode, or driven by another role →
don't wait in a loop: the asset's status is **"Unity check pending"**; tell the user "The model is ready; it
is waiting for the check in Unity. When you open Unity, I'll take a picture of it in the game and show you." and finish everything else.

## 3D

- Files: props in `Assets/_Game/Models/<Name>/`, characters in `Assets/_Game/Characters/<Name>/`, textures beside
  them. After copying, `refresh_unity` and check `read_console`.
- Import (`manage_asset`): scale as exported with the Unity preset (the size must match the real size; check the
  bounds), no imported cameras or lights, materials not embedded; rig Humanoid or Generic as the technical-artist
  said; clips named, loop flags on cycles.
- Materials (`manage_material`): reuse `Assets/_Game/MaterialLibrary/` first; new ones go there, on the project's
  shader (URP Lit unless the art direction names another), textures assigned.
- Prefab (`manage_prefabs`): a prefab under `Assets/_Game/Objects/<Set>/` (characters under
  `Assets/_Game/Characters/<Name>/`), or a **prefab variant** of an existing base when the asset is a variation.
  Colliders: primitives (Box, Capsule, Sphere) shaped to the object; a MeshCollider only convex and only when
  primitives can't fit. Moving parts keep their pivots as child objects.

## 2D

- Import as Sprite (2D and UI): Single or Multiple (sheets), pixels per unit from the art direction or the
  technical-artist, pivot from the source (SpriteCast `sprite.json` anchor), Point filter and no compression for
  pixel art, otherwise bilinear with the project's compression; max size no larger than needed.
- 9-slice borders for UI panels (`unity:sprite-editor`); an atlas per set or screen (`unity:manage-sprite-atlas`).
- Sprites, icons and textures stay image files (protocol §5); UI that uses them is a prefab.

## Place and capture (the done gate)

1. Put the prefab where it will be used: the target scene the brief names, else the scene that holds the game
   camera and the asset's neighbours (for a desk prop, the desk scene), else `TestLevel`. Tell the user before
   switching or saving a scene ("I'll open the scene, put the new object (<object>) in it and save; is that OK?"); never Play
   with a dirty scene.
2. Capture what the player sees:
   - **World assets** (3D, sprites in the world): `manage_camera(action="screenshot", camera="<game camera>",
     include_image=True, max_resolution=1024)`; if there is no game camera yet, place one at the stated gameplay
     distance (`view_target`, `view_position`).
   - **UI / HUD / menu art** (icons, panels, cards): leave `camera` out — `manage_camera(action="screenshot",
     include_image=True, max_resolution=1024)` with the screen open. Passing `camera` renders that camera
     directly and leaves out Screen Space - Overlay canvases, so the icons would be missing from the picture.
     The Game view must be open (Play mode, announced first, if the HUD is built at runtime), at the project's
     target resolution when the tool can set it. If the icons still don't show, the status is "Unity check pending".
   Use `include_image=True`: a plain screenshot is saved into `Assets/`; keep evidence in the brief's evidence
   folder (default `Docs/Briefs/<task>/`), not in `Assets/`.
3. Look at it against the art direction: scale next to its neighbours, silhouette readable at that distance,
   colours inside the palette, lighting consistent. Fix and recapture before showing.
4. Show the picture to the user. Animation or effects: a short video and GIF as well (protocol §7): announce
   Play, take a run of `manage_camera` screenshots (`include_image=False`, files in the evidence folder) while the
   clip plays, join them with ffmpeg; no way to capture motion → the motion part stays "Unity check pending".

## Done

Imported with the right settings, prefab (or variant) in `Assets/_Game/...`, placed, captured from the gameplay
camera, looked at, shown. Any of these missing → "Unity check pending", never "done".
