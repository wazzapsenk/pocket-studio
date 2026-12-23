# Route: a sprite at the game's camera angle

**When**: a 2D game, or a fixed/orthographic camera whose world is drawn as sprites, needs an object or a
character seen from the game's exact angle (2:1 or true isometric, 3/4 top-down, front view): props and
furniture, 8-direction walking (running, jumping, slashing) characters, sitting, pixel-art sprites at arcade
size. Flat art with no camera angle (icons, portraits, UI) → `route-2d-art.md`.

**Inputs**: the game's view (2:1, true isometric or another pitch), frame or sprite height in pixels, pixels per
unit in Unity (technical-artist), facings and actions, the style picture from the art direction. SpriteCast asks
only what is missing; answer from the art direction instead of asking the user again.

## Steps

1. **Owned 2D packs** at the same angle: verdict table (pack | verdict | why). Angle or style mismatch = out.
2. **SpriteCast, the studio way** (optional third-party plugin): load `pocket-studio:sprites` together with `spritecast:spritecast` and follow
   them. In short: every SpriteCast script runs through the adapter (drawing by Codex on the ChatGPT plan, free);
   props need no 3D model (block guides); a detailed prop or a walking character needs a Tripo model as the
   sprites skill says (credits, inside the plan); characters are rigged and animated for free with Blender +
   Mixamo; `render` and `draw` steps are looked at before going on.
   Walking character, Tripo MCP: `tripo_multiview_to_model` with `front`, `left`, `right` (= `side.png`) and `back`
   (each view uploaded through a grant), `family: hd`, `model_version: v3.1-20260211`, `texture: true` (2K),
   no quad, one stable `idempotency_key`; the cheapest multiview (~25 credits, estimate); the face count is cut
   later by the sprites skill's `prep` step. Plan max 2 paid calls (a thin-hands redo is common).
   **The user's three hand moments** (say each in plain words in their language before it happens, then wait):
   - Mixamo sign-in: "For the movements you need to sign in to Mixamo (with your Adobe account). Sign in on the page I
     opened and tell me when you're done; never write your password to me."
   - Upload: first open the folder with the file selected (Windows: `explorer /select,"<path to mixamo.zip>"`; macOS:
     `open -R <path>`), then: "Now please drag the file I prepared onto the page: take mixamo.zip from the folder I
     opened and drop it on the box in the open page. I'll do the rest."
   - Each download: "A 'Save' window will open; press Save." Files land in Downloads; move them to `<work>`.
   Pixel numbers (frame height, pixels per unit) are never asked from the user: match the project's other sprites, else
   the technical-artist's default; state them in the plan.
   **SpriteCast, Codex or Tripo missing** → the free fallback: a model from a free library or built in Blender
   (`route-3d-prop.md`, `route-3d-character.md`), rendered in Blender with an orthographic camera at the game's angle,
   one transparent PNG per facing and frame, the same light and pixel height for the whole set.
3. **Pixel-art sprites**: SpriteCast's pixel steps (`pixelart.py`, `proppixel.py` through the adapter) for
   camera-angle pixel sprites; `pixel-plugin` (Aseprite) for small hand-pixelled sprites and tiles only when
   Aseprite is installed (it is a paid app: never buy it).
4. **Into Unity** → `unity-finish.md`, 2D part: `sprite.png` / `shadow.png` imported as sprites with the
   `sprite.json` anchor as the pivot, Point filter for pixel art, one atlas per set via
   `unity:manage-sprite-atlas`. Sprites are image files in the project, never drawn at runtime.

## Batches

Several props or characters: one plan (`gates-and-records.md`); only Tripo models cost credits, drawing is free.
The first sprite of the set (its style and size next to the game's other sprites) is approved before the rest.
Job: the one rule in `gates-and-records.md` ("Batch jobs"): characters → `blender-character-artist` owns
`model`, props → `2d-artist`.

## Approval points

The plan (for a set, or whenever Tripo credits are involved) → the style picture / first `draw` result → the
first finished sprite set
→ the Unity screenshot with the sprite placed among the game's other sprites.

## Done

Sprites imported with the right pivot, size and filter, in the atlas, placed in the target scene or `TestLevel`
and captured from the game camera; for walking characters a short video/GIF of the walk in Unity; provenance rows
for every generated file that stays in the repo (the finished sprites, the design picture, a kept Tripo model;
work files left in `<work>` get none); report. Otherwise "Unity check pending".
