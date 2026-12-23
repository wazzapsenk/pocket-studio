# Route: a room, building, modular kit or terrain

**When**: walls, floors, doors and windows, room shells, buildings, dungeon or level kits, terrain, set dressing
laid out as a space. Single hero objects inside the space → `route-3d-prop.md`.

**Inputs**: the art direction (era, place, materials, light), camera and gameplay distance, the playable layout
or a sketch, the grid size and texel density from the technical-artist (state them in the plan if none exist).

Generation is the wrong tool here: a generator makes one object, never a scene, a ground or parts that snap
together. Use it only for single hero props inside the kit.

## Steps

1. **Owned packs** (environment packs are the most likely fit): verdict table (pack | verdict | why). A pack that
   fits in shape but not in look can still serve with materials swapped to the project library.
2. **Free library**: `blender` MCP `search_assets` for Poly Haven (CC0) textures, HDRIs and models; Sketchfab only
   with its license recorded.
3. **Hand-build in Blender** (free):
   - Layout not play-tested yet → **greybox it in Unity first** with ProBuilder (unityMCP `manage_probuilder`,
     see `tool-ladder.md`) at real scale in `TestLevel`, capture from the gameplay camera, show it, and take the
     measurements (`get_mesh_info` bounds: room sizes, door and corridor widths, heights) into the Blender kit.
     The greybox is a measuring tool: the kit replaces it, it never ships. ProBuilder missing → start at the
     Blender blockout.
   - Blockout first at real scale on the agreed grid (`blender-environment-kits` modular kit metrics and
     validation: grid, pivots at grid corners, seams, texel density; `blender-hardsurface-modeling`).
     **Show a screenshot from roughly the gameplay camera before detailing**: changes are cheap here.
   - Detail and materials: trim sheets and tiling textures (`blender-texturing`, `blender-pbr-materials`),
     `blender-stylized-npr` for painted or toon looks.
   - Terrain and scatter: `blender-environment-kits` (heightmaps, splat maps for Unity) or
     `blender-workflow-recipes` recipe 6 "Procedural environment".
   - Collision: simple boxes per piece (`UCX`-style shapes or Unity primitives, the technical-artist decides).
4. **Gate**: `blender-asset-qa` on each piece (`--profile game`), plus a kit check that pieces meet without gaps or
   z-fighting. Failing checks: at most three fix-and-recheck rounds per piece; after the third failure stop and
   report what fails and the options (`gates-and-records.md` "Fix rounds").
5. **Export**: `blender-export-pipelines` `export_asset.py --preset unity --batch` (one FBX per piece, each at the
   origin) → `Assets/_Game/Models/<Kit>/`. Then `unity-finish.md`: one prefab per piece under
   `Assets/_Game/Objects/<Kit>/`, and a test layout of the pieces in `TestLevel`. Dressing the real room or level
   from the finished prefabs → `route-scene-assembly.md`.

## Approval points

Pack verdict → the Unity greybox (when used) → blockout screenshot → material pass on 2-3 key pieces → the test
layout in Unity.

## Done

The pieces snap on the grid in Unity, the test layout is captured from the gameplay camera in the game's
lighting, QA passed, third-party rows written for non-CC0 sources, report sent. Otherwise "Unity check pending".
