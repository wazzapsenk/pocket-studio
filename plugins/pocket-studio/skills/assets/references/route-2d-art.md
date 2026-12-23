# Route: illustration, portrait, UI art, icon, key art

**When**: flat 2D art with no game-camera angle: icons (menu, inventory, skills), UI art (panels, frames,
buttons, cards), character portraits and expressions, illustrations, style frames, concept images, key art.
Sprites at the game's camera angle → `route-2d-sprite.md`.

**Inputs**: the art direction (style, palette, line, light), where it shows and at what size on screen
(technical-artist / ui-ux-engineer: pixel size, 9-slice or not; for an existing screen read the size from the
buttons' `RectTransform`/`Image` in Unity), count and list (for a menu read its buttons in Unity, propose one
icon per button and confirm the list in the plan), the game's own style frames or
already approved art as references. Store capsule sizes come from the steam-marketing-manager.

## Steps

1. **Owned packs** (UI kits, icon packs): verdict table (pack | verdict | why).
2. **Free sets** with a clear license (CC0 first), downloaded with the user's yes; non-CC0 → a "Third-party
   sources" row.
3. **Codex drawing** (free; `tool-ladder.md`): `python ADAPTER draw <work>/<set>/<name>.png "<prompt>"
   [references] --size <WxH>` (square for icons, `1024x1536` portrait, `1536x1024` landscape).
   - **Consistency**: draw the first item, get it approved, then give the approved image as image 1 to every
     next one ("same style, line, lighting and palette as image 1; a new subject: ..."). For a set of icons,
     list the set in the plan with one line per icon.
   - **Transparency**: Codex returns an opaque image. Ask for a flat single-colour background that the art does
     not use (e.g. pure magenta), remove it with a few lines of Pillow (colour key plus a 1 px edge clean-up) and
     check the result on a dark and on a light background. Picsart `picsart_image_remove_bg` is the paid
     alternative (gate `picsart`, inside a plan).
   - **Size**: draw large, downscale to the final pixel size once; look at it at its real on-screen size.
4. **ComfyUI** (local, free, needs a GPU): bulk variants or a trained style (`comfy` plugin, `comfyui-core`,
   `ai-toolkit-trainer` for a LoRA on the game's own approved art).
5. **No generator on this computer** (no Codex, no ComfyUI): say so and offer owned or free packs, or simple vector
   art (SVG shapes in the art direction's palette, exported to PNG) for icons and panels.

## Into Unity

→ `unity-finish.md`, 2D part: Sprite (2D and UI) import, sizes and compression per the technical-artist, 9-slice
borders for panels (`unity:sprite-editor`; `unity:sprite-segment-3x3grid` to cut a 3x3 sheet), one atlas per
screen or set (`unity:manage-sprite-atlas`). UI screens that use the art are built as prefabs by the
ui-ux-engineer, never drawn in code.

## Approval points

More than one item: the plan first (`gates-and-records.md`; with Codex it is free: list and approval points
only, credits only for Picsart or ElevenLabs) → the first item (style, line, palette) → the rest → the set side by
side → the Unity screenshot of the screen or HUD at the target resolution, with the icons placed on the screen's
existing buttons (tell the user which buttons first; the screen prefab is edited by the ui-ux-engineer or the session).

## Done

Every item imported, in the atlas, seen in its real place in Unity (menu, HUD, card) with a screenshot; every
generated file kept in the repo has a provenance row; report. Otherwise "Unity check pending".
