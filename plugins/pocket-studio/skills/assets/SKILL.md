---
name: assets
description: >-
  Pocket Studio route for any visual game asset, 3D or 2D, from a plain request to a checked Unity prefab -
  "I need a table", "a walking character", "an icon", "an effect", "furnish the room", "build the scene",
  asset/model/prop/sprite/icon/texture/animation requests. Picks the cheapest good source (owned
  packs, free libraries, generation, hand-build) with the tools installed, asks before any credits, finishes in
  Unity at gameplay distance and logs generated files. Load `pocket-studio:studio-protocol` with it.
---

# Game assets, 3D and 2D (router)

Load `pocket-studio:studio-protocol` first. This skill only decides the route and the gates; the craft lives in
the skills each reference file names. Open the reference file for a step when you reach it, not before.

The person asking may be a developer or a non-coder working alone on a computer with only Unity
and Claude. Every message to the user follows section 10 below (quoted messages are examples: say them in the user's
own language). Every route has a free path that needs no extra account or paid tool.

## 1. Intake

1. Find the game: the project you are in (else ask which game). Read `Docs/ART_DIRECTION.md`, the project
   `CLAUDE.md` (its `## Stack` line holds the camera, e.g. `camera: Fixed desk camera`) and the design doc.
   If the project already has what they ask for (look in `Assets/` and the art direction's object list), show it
   and ask once: "The project already has one of these: [picture]. Do you want a new one, or shall we change this one?"
2. From the request take: what, how many, where it is seen (camera, distance), references. Ask only what is
   missing, **at most three short questions in one message**, e.g. "Where will this object be seen in the game, and how
   close to the camera?", "How many do you need?", "Do you have an example picture?". Also missing-and-needed: for a
   character "what do they look like?" (a short description) and which moves (only walking, or idle/running too); for a
   set the list ("which six icons?"; for a menu read its buttons in Unity and propose the list instead of asking). Never
   ask the user for pixel sizes or triangle counts: take them from the project's existing assets or the technical-artist
   defaults and state them in the plan.
3. **No `Docs/ART_DIRECTION.md`** (soft gate): the three questions are camera (skip if `CLAUDE.md` has it and ask
   the gameplay distance instead; also whether the game is made of drawings (2D) or 3D models, since "seen from
   above" fits both), style references, palette or mood. Write a minimal `Docs/ART_DIRECTION.md`
   from the answers (template below), then offer: "If you like, we can first prepare a full art
   direction with the creative director role; or we carry on with these short notes." Continue on their choice.
   The art-direction questions come first. If the count or the gameplay distance is still missing after the
   answers, ask them in one second short message (again at most three questions); never more than two rounds.
4. References of other games or artists are for looking only: never give third-party art, photos or other games'
   assets to a generator as input. Inputs are the game's own style frames and images approved in this flow.

Minimal art direction (English, filled from the answers; the creative-director extends it later):

```
# <Game> - Art Direction (minimal, <date>)
Camera: <type, angle, gameplay distance>
Style: <2-3 words + the references named, as words>
Palette / mood: <colours, light, mood>
Rules: <anything the user said to avoid or keep>
Status: minimal, from the asset intake; a full direction is the creative-director's.
```

## 2. Tool check → `references/tool-ladder.md`

Check which tools are available right now (the table says how). A missing tool changes the route: offer a free
install with a yes, or take the next rung (only Unity and UnityMCP are required; the rest is optional). Never pretend a step ran.

## 3. 2D or 3D, and the route file

From the art direction and camera: a free 3D camera → 3D; a 2D game, or a fixed/orthographic camera whose world
is drawn as sprites → 2D (sprites at the camera angle come from 3D renders through SpriteCast). Mixed games
follow the art direction per asset (e.g. 3D desk, 2D portraits on the monitor).

| The asset | Route |
|:--|:--|
| A 3D object or prop (furniture, pickups, desk items) | `references/route-3d-prop.md` |
| A 3D character or creature, rigs, animation | `references/route-3d-character.md` |
| A room, building, modular or level kit, terrain | `references/route-environment-kit.md` |
| Dressing a room, level or stage in Unity from approved prefabs | `references/route-scene-assembly.md` |
| A sprite at the game's camera angle (prop, 8-direction character, pixel-art sprite) | `references/route-2d-sprite.md` |
| Illustration, portrait, UI art, icon, key art, concept image | `references/route-2d-art.md` |
| Pixel FX, particle effect, texture, material, skybox | `references/route-vfx-texture.md` |

## 4. Source ladder (per asset)

Stop at the first rung that meets the art direction; say which rung and why.
1. **Owned packs** (`studio new-project sources`), judged against the art direction: a short table
   pack | verdict | why.
2. **Free libraries** (`blender` MCP `search_assets` / `import_asset`: Poly Haven CC0, Poly Pizza, Sketchfab
   with its license recorded).
3. **Generate**: with the generators that are connected: 3D → Tripo image-to-3D from an approved concept image (text-to-3D only for blockouts); 2D at the
   camera angle → `pocket-studio:sprites`; 2D art → Codex drawing (ComfyUI for bulk); pixel FX → `pixelfx`.
4. **Hand-build in Blender** (`blender-agent-skills`, `blender-workflow-recipes` first): kits, architecture,
   simple shapes, or when generation can't hold the style.

**Rung 4 before rung 3** for an object with moving parts, exact dimensions, or a boxy/mechanical hard-surface
shape (drawer, monitor, door, desk, machine): a generated mesh is one fused lump, and separating its parts costs
more than building them. Organic, soft or irregular objects keep the order above.

## 5. Animation ladder → `references/route-3d-character.md`

Pack clips → Mixamo (free) → Tripo rig/retarget/motion (credits) → video mocap (when a tool for it is installed) → hand-keyed in Blender.

## 6. Finish

- **Blender (3D)**: cleanup with the `blender-workflow-recipes` AI/downloaded-asset recipe, scale and pivot,
  materials, LODs/collision per budget, `blender-asset-qa` gate, export with the `blender-export-pipelines`
  Unity preset (steps in each route file).
- **Unity** → `references/unity-finish.md`. An asset is **done only after a Unity screenshot at gameplay
  distance**; otherwise its status is "Unity check pending" (to the user: "waiting for the check in Unity").

## 7. Records → `references/gates-and-records.md`

One provenance row per generated file kept in the repo (`Docs/Art/GENERATED_LOG.md`, created if missing);
non-CC0 free assets in its "Third-party sources" section; report in the protocol §10 format.

## 8. Batches and gates → `references/gates-and-records.md`

- More than one asset, or any credits: **one plan message first** (list, route per asset, counts, credit
  estimate labelled "estimate", approval points), then wait for a yes. It goes after the free rungs were checked
  and before the first drawing that leads to a paid step.
- After the yes the main session runs `studio batch approve <gate> <count> --note "..."` for **the first asset's
  calls only**; after the user approves the first asset it runs `studio batch clear`, then approves the rest (M minus
  the calls actually used, never above M in total). When the batch is finished, or the single asset is done or
  cancelled, it runs `studio batch clear`. Studio subagents never run either (they list it under *Needs
  approval*).
- No extra spending, ever (rule text in the reference). Low balance → stop and ask which alternative.
- Two or more assets open a `blender-asset` job so a cut session resumes (one asset needs no job); the producer
  drives it, the user never types it. A plan with nothing paid records nothing with `studio batch`.

## 9. Who does what

| Step | Role |
|:--|:--|
| Art direction, concept/style approval, 2D art direction | `pocket-studio:creative-director` |
| 2D production: sprites, UI art, icon drawing, sheets, pixel FX sheets, illustrations, backgrounds, pixel art | `pocket-studio:2d-artist` |
| Budgets, import settings, 2D in Unity (import, atlases), shaders, VFX, textures | `pocket-studio:technical-artist` |
| Props, kits, architecture in Blender | `pocket-studio:blender-environment-artist` |
| Scene assembly in Unity from approved prefabs (`references/route-scene-assembly.md`); lighting and post stay with the technical-artist | `pocket-studio:blender-environment-artist` |
| Characters, rigs, animation in Blender | `pocket-studio:blender-character-artist` |
| UI screens built from the UI art, placing icons on them | `pocket-studio:ui-ux-engineer` |
| In-game check on request, regression | `pocket-studio:qa-tester` |

The producer (`pocket-studio:producer`) dispatches; for one small asset the session does it directly. One role at
a time per Blender instance and per Unity Editor.

## 10. Plain words

Every message to the user says, in plain words in their own language: what will happen,
what it costs, what they need to approve. Show images inline (concept, Blender review sheet, Unity screenshot).
No commands, no file paths to type, no jargon (say "3D model", "how it looks in the game", not "FBX import"). The user never
types a command; you run everything. Sign-ins happen only on the page a tool opens, by the user; never type a password.
