---
paths: ["Assets/**/*.cs", "Assets/**/*.asmdef"]
---
# Unity C# (Pocket Studio rule)

- Unity compiles C# 9: `record`/`init` need an `IsExternalInit` shim; no `#nullable` or global usings
  unless the project already uses them. Never invent Unity APIs; check with `unity_reflect` /
  `unity_docs` or existing code for this Unity version.
- Never hand-edit `.unity`, `.prefab`, `.asset` or `.meta` YAML; use MCP tools. Never touch GUIDs.
- After a C# change: request compilation, wait until `is_compiling == false`, read the console; zero
  new errors or warnings before using the new type.
- Tuning values in ScriptableObjects; dispose subscriptions, honor CancellationTokens, kill tweens on
  destroy; no per-frame allocations in hot paths.
- New asmdef, package or DI pattern is an owner decision.
