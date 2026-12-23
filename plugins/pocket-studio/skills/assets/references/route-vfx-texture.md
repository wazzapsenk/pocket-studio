# Route: pixel FX, particle effects, textures, materials

**When**: effects (explosions, pickups, hits, magic, weather, UI sparkles) as pixel sprite animations or Unity
particles; textures and materials (tiling surfaces, trim sheets, decals, painted albedo); skyboxes and HDRIs.

**Inputs**: the art direction (palette, light, pixel or painted), where the effect plays and its size on screen,
the frame rate and length, the render pipeline (URP in studio projects) and budgets from the technical-artist.

## Pixel FX and sprite animations

Drawn/rendered by 2d-artist; imported by technical-artist.

1. **Owned VFX packs**: verdict table (pack | verdict | why).
2. **`pixelfx`** (free; skill `pixelfx:pixelfx`): pick from its 244 ready effects, recolour to the game's
   palette, adjust, render a sprite sheet for Unity; or draft a new one with its draft → render → look → refine
   loop. Show the preview GIF.
3. **`pixel-plugin`** (`pixel-art-animator`) for hand-pixelled frames, only when Aseprite is installed.
4. Into Unity: the sheet imported as a Multiple sprite (Point filter, no compression), an animation clip asset
   and a prefab, per `unity-finish.md`.

## Particle and shader effects (3D or 2D)

Built in Unity by the `pocket-studio:technical-artist` as assets (particle or VFX Graph prefabs, materials,
Shader Graph), never as code. Owned VFX packs first; textures for the particles from `pixelfx` frames, Codex
drawings or Poly Haven.

## Textures and materials

1. **Owned texture packs** → **Poly Haven** (CC0) textures and HDRIs via `blender` MCP `search_assets` /
   `import_asset`.
2. **Codex drawing** for painted or stylised textures (`tool-ladder.md`): ask for a seamless tiling texture, then
   check the tiling by offsetting it by half (seams in the middle are fixed by redrawing or blending); ComfyUI for
   bulk variants.
3. **Blender**: materials and bakes (`blender-pbr-materials`, `blender-texture-baking`, `blender-texturing`
   trim sheets), exported textures beside the model.
4. **Unity**: materials in `Assets/_Game/MaterialLibrary/`, the project's shader (URP Lit unless the art
   direction names another), texture import per the technical-artist.

## Approval points

Effect preview GIF or texture swatch on a test object → the plan if anything costs credits → the effect or the
material in the game scene.

## Done

Effects: a short video/GIF captured in Unity at gameplay distance (motion needs video, protocol §7). Textures and
materials: a Unity screenshot on the real object in the game's lighting. Provenance rows for generated files kept
in the repo; report. Otherwise "Unity check pending".
