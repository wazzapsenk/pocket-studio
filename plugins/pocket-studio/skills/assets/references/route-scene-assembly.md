# Route: assembling a room or level in Unity from approved prefabs

**When**: a whole room, level or stage is dressed in Unity from prefabs that already passed their own route
("furnish the room", "build the scene", "lay out the level"). One prefab placed for its own done gate → `unity-finish.md`.
This route never models, draws or generates: a missing or wrong asset goes back to the matching route
(`route-3d-prop.md`, `route-environment-kit.md`, `route-2d-sprite.md`) and its row waits.

**Inputs**: the game-designer's level spec with its dressing list (`studio-protocol`
`references/design-modes.md` §2: props by zone, quantity, size class, source), **approved prefabs only** (status
done, never "Unity check pending"), the game camera, the art direction, the target scene the spec or brief names.
No dressing list → ask the game-designer for one; don't invent what goes where.

**Who**: `blender-environment-artist` places; lighting and post-processing stay with the `technical-artist`,
interactable logic and wiring with the `unity-developer`. One role drives a Unity Editor at a time (protocol §6).
Nothing here is paid and nothing is generated, so no credit plan and no provenance rows.

## Steps

1. **Check the list against the project**: a table item | zone | quantity | prefab | status. A row without an
   approved prefab is **missing**: name its route, don't substitute another asset. If rows are missing, ask once:
   "These pieces on the list aren't ready yet: <list>. Shall we make them first, or shall I start with what we have and
   leave their places empty?"
2. **Connect and open the scene** as in `unity-finish.md` "Connect"; tell the user before switching or saving a
   scene. Unity not reachable → "Unity check pending".
3. **Place by zone from the dressing list**: one parent object per zone (`Dressing/<Zone>`), prefab **instances**
   (`manage_prefabs` / `manage_gameobject`; `batch_execute` for many), the quantity the list gives. Never unpack a
   prefab or copy its mesh. Finish and show one zone before the rest.
4. **Scale, rotation, grounding**: the prefab's scale stays (a wrong size is fixed in the asset's route, not on the
   instance); kit pieces on the grid; furniture aligned to walls and neighbours, clutter turned a little so it
   doesn't look stamped; everything sits on its surface: nothing floats, nothing sinks into another object.
5. **Colliders and interaction points kept from the prefabs**: don't remove, reshape or move them on the
   instance. Interactables go where the spec puts them. The player path and the sightlines of each beat in the
   spec stay clear.
6. **Capture from the gameplay camera** (`unity-finish.md` "Place and capture" step 2), one picture per zone or
   beat the spec names.
7. **Compare and fix**: against the art direction (palette, density, silhouettes readable at that distance, scale
   next to neighbours) and the spec (path, sightlines, quantities). Fix and recapture, at most three rounds
   (`gates-and-records.md` "Fix rounds"). Lighting or post looks wrong → a note for the technical-artist, not your
   change.
8. **Show** the pictures: "<Zone> is in place, this is how it looks in the game: [picture]. Shall I go on like this, or is there
   something to change?"

## Approval points

Missing rows (if any) → the first zone from the gameplay camera → the whole scene.

## Done

Every dressing-list row is placed or listed as missing with its route; instances are intact prefabs with their
colliders and interaction points; each zone is captured from the gameplay camera and matches the art direction;
the scene is saved with the user's yes; report sent (the table from step 1 with the final status). Without the
captures: "Unity check pending".
