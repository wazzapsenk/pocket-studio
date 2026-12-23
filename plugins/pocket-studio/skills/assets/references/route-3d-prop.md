# Route: a 3D object or prop

**When**: one object or a set of separate objects seen through a 3D camera (desk items, furniture, pickups,
clutter, an animated prop with simple moving parts). Rooms and modular pieces → `route-environment-kit.md`;
anything that bends → `route-3d-character.md`.

**Inputs**: the art direction (style, palette, materials, light), camera and gameplay distance, the real size
(cm), the budget (triangles, texture size) from the technical-artist or the art direction; if neither has one,
measure against `blender-game-optimization` (`mesh_stats.py --budget <platform>`) and state it in the plan. Which
parts move (lid, handset, door) and their pivots.

## Steps

**Order**: an object with moving parts, exact dimensions, or a boxy/mechanical hard-surface shape (drawer,
monitor, door, desk, machine) goes to rung 4 (hand-build) before rung 3 (Tripo): a generated mesh is one fused
lump, and separating its parts costs more than building them. Organic, soft or irregular objects keep the order
below.

1. **Owned packs.** `studio new-project sources`, plus packs already in the project's `Assets/`. Shortlist by
   name; to see what is inside a pack that is not imported, list its file names without importing (a
   `.unitypackage` is a gzip tar: read each folder's `pathname` file with Python `tarfile`); candidates already
   imported in `Assets/` are looked at in Unity (a screenshot); importing a new pack
   adds many files to the project, so ask first. Write the verdict table (pack | verdict | why) into the report. A fit → `unity-finish.md` (material swap to the
   project library only if the art direction needs it). No fit → next rung.
2. **Free library.** `blender` MCP `search_assets` (Poly Haven CC0 first, Poly Pizza, Sketchfab). Show the user
   the previews of the 1-3 best matches; download with `import_asset` (ask first when the source asks for an
   account or a license choice). Record the license: non-CC0 → a "Third-party sources" row. Then **Blender
   finish** below.
3. **Generate (Tripo).** First send the plan (`gates-and-records.md`) and wait for the yes: generation leads to
   paid calls, and the concept image is the plan's first approval point.
   a. **Concept image** (free): `python ADAPTER draw <work>/concept/<name>.png "<prompt>" [style frame]` (see
      `tool-ladder.md`). Prompt: one object alone, three-quarter view from slightly above, plain light grey
      background, no shadow on the ground, the art direction's style and palette in words; image 1 = the game's
      own style frame when it has one. Never third-party art as input. **Show it; the user approves or asks for
      changes** (free, so redraw freely, but it decides everything after). The approved one moves to
      `Docs/Art/Concepts/<name>.png` and gets a provenance row.
   b. **Image-to-3D** (credits, inside the approved plan, see `gates-and-records.md`):
      - MCP: `tripo-studio-mcp` flow: `tripo_create_image_upload_grant` → PUT the PNG → `tripo_image_to_model`
        with the grant's `object_key` as `image_key` and one stable `idempotency_key` per asset → poll `tripo_get_model_task` to
        success → look at the preview (`tripo_get_model_asset`) → `tripo_export_model` as GLB (or FBX) →
        `tripo_get_model_export` → download to `<work>/tripo/<name>.glb`.
        Settings (names from `tripo-studio-mcp` `references/generation.md`; the live schema wins): `family`,
        `model_version` and `texture` are required. Simple props: `family: smart_mesh`, Smart Mesh P1
        (`Nexus-v1.0-20260214`, triangles only, the cheaper one) unless quads or `symmetry` are needed (then P2; for
        triangles on P2 set `quad: false`, its default is quads), `face_limit` at the prop's triangle budget
        (P1 500-20,000; default 5,000; the live schema wins) — game-ready topology, less cleanup. `texture: true`
        with the default 2K quality unless the art direction paints the texture by hand in Blender.
        Detailed hero props: `family: hd` with `face_limit` set near the budget: HD v3.1 with `quad: true` allows
        500-50,000 (the triangle HD versions start at 20,000, so decimate in Blender). Never leave HD at its default
        face count (1-2 million). The cost changes with these settings: put the chosen ones and their price in the plan.
      - Website (MCP missing): studio.tripo3d.ai → image to 3D, put the concept into the page's file input the way
        `pocket-studio:sprites` does (`serve_uploads.py` + a page script), read the credits the page shows, generate,
        download the GLB (the user clicks Save once; files land in Downloads, move them to `<work>/tripo/`).
      - Text-to-3D (`tripo_text_to_model`) only for blockouts or very simple clutter.
      - Neither available: `blender` MCP `generate_3d` from the concept image (gate `generate_3d`), or rung 4.
   c. Before showing, compare the model preview against the approved concept image for silhouette, proportions
      and palette, and fix or report mismatches. Show the model preview before any Blender work. Bad shape → fix the concept image, not the model; a retry is
      a new paid call and counts against the plan.
4. **Hand-build in Blender** (free): `blender-workflow-recipes` recipe 1 (mid-poly, no bake) or 2 (high → low
   baked hero), with `blender-hardsurface-modeling`. Right for flat and simple items (papers, binders, boxes,
   cables) and whenever generation can't hold the style.

## Blender finish (every source except an owned pack used as it is)

Work in Blender live (`blender` MCP, or Blender's own MCP) or headless (`studio blender`, the
`blender-agent-skills` scripts as `blender-core` runs them). Keep the `.blend` in the project's art-source folder
(the one it already uses, else `ArtSource/3D/<name>/`), never in `Assets/`.

1. **Cleanup**: `blender-workflow-recipes` recipe 5 "Cleaning AI-generated / downloaded assets": real size from
   the world bounding box, origin at the bottom, ground at z=0, apply transforms, `scene_audit.py --fix`,
   `make_lods.py --cleanup`, decimate to budget, re-UV and re-bake if the UVs are fragmented.
2. **Moving parts**: separate objects, origin on the hinge or pivot, named for what they are.
3. **Materials** toward the art direction (`blender-pbr-materials`, `blender-texturing`, `blender-stylized-npr`
   for painted/toon looks). Texture size per budget.
4. **LODs and collision** only if the budget asks (`blender-game-optimization`).
5. **Gate**: `blender-asset-qa` — `qa_check.py --profile game` passes and a look from several angles in
   material and wireframe. Before showing the user, compare the review sheet against the approved concept image
   for silhouette, proportions and palette, and fix or report mismatches (no concept image: against the art
   direction). Show the review sheet to the user. Failing checks: at most three fix-and-recheck rounds per asset;
   after the third failure stop and report what fails and the options (`gates-and-records.md` "Fix rounds").
6. **Export**: `blender-export-pipelines` `export_asset.py --preset unity` → FBX into
   `Assets/_Game/Models/<Name>/` (textures beside it); re-import check of size. Then `unity-finish.md`.

## Approval points

Pack/library candidates shown (free rungs need no plan) → the plan with credits (one yes, `gates-and-records.md`)
→ the concept image (free) → the first model alone → the QA sheet (shown, objections fixed) → the Unity
screenshot.

## Done

QA passed; the prefab is in the target scene or `TestLevel` with a screenshot from the gameplay camera that
matches the art direction; provenance rows written (concept and model are two rows); report sent. Without the
Unity screenshot: "Unity check pending".
