---
paths: ["Assets/**/*.cs", "Assets/**/*.prefab", "Assets/**/*.uxml", "Assets/**/*.uss"]
---
# Visuals live in assets, not code (Pocket Studio rule)

- UI is built as prefabs/prefab variants edited in the Editor. Colors, fonts, spacing, sprites and
  tween values come from the prefab or a ScriptableObject (theme/palette/style), never from
  `new Color(...)` or other literals in C#.
- Sprites/icons/textures are image files imported as sprites, not drawn or generated at runtime.
- Materials, VFX, animation are assets (`.mat`, VFX prefabs, `.anim`, Animator, Timeline).
- Code generation is a fallback only: it writes asset files once (create-if-missing), reads values
  from a ScriptableObject, and never re-saves over an asset that may have hand edits.
- Touching existing code-built UI (e.g. editor `*Setup.cs` scripts that rebuild prefabs): move the
  part you touch into the prefab/SO, or report it as follow-up debt.
