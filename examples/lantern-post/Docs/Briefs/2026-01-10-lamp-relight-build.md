# Brief: relight a lamp post

Role: pocket-studio:unity-developer
Goal: the player can relight a lamp post by holding a key next to it.
Read first: `Docs/DESIGN.md`, Main systems.

## Scope
- `LampPost` component and `LampConfig` ScriptableObject (radius, burn time, hold time).
- Not in scope: the light's behaviour, sound, final art.

## Acceptance
1. Holding the key for the configured time lights the post; letting go early does not.
2. The post goes out after its burn time.
3. Radius and times change from the asset, with no code edit.
4. EditMode tests cover 1 and 2.
