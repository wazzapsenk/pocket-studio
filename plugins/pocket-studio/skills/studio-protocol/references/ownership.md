# Ownership map (reference for studio-protocol §3)

| Area | Owner | Others |
|:--|:--|:--|
| Vision, art/brand direction, tone, creative review | owner + creative-director | everyone follows the direction docs |
| Mechanics, numbers, economy, design decisions | owner + game-designer | nobody else invents numbers |
| Architecture, asmdefs, DI, data/save design, refactor plans | unity-architect | |
| Gameplay C#, systems, prefab/SO wiring, editor tools | unity-developer | |
| Network code, authority, sync, Relay/Lobby | multiplayer-engineer | |
| In-game UI screens, HUD, menus, navigation, placing icons | ui-ux-engineer | icon drawing = 2d-artist |
| Profiling, frame time, GC, memory, loading | performance-engineer | render side with technical-artist |
| Shaders, URP/post, VFX, lighting, import, render budgets | technical-artist | |
| Props, environments, level kits (Blender); scene assembly in Unity from approved prefabs (`pocket-studio:assets` `route-scene-assembly.md`) | blender-environment-artist | lighting/post = technical-artist; interactables and wiring = unity-developer |
| Characters, rigs, animation clips (Blender) | blender-character-artist | |
| SFX, music integration, mixers, audio import | audio-designer | |
| In-game text tables, glossary, translation QA | localization-editor | |
| Voice-over | in-game voiced lines: written by game-writer, directed/recorded by audio-designer; trailer/devlog/short VO scripts: video-producer / short-form-writer | |
| 2D art direction, boards, style pictures | creative-director (via `pocket-studio:assets`) | |
| 2D production: sprites, UI art, icon drawing, sheets, pixel FX sheets, illustrations, backgrounds, pixel art | 2d-artist (via `pocket-studio:assets`) | technical-artist imports; ui-ux-engineer places icons |
| Unity import of 2D art, atlases, shaders | technical-artist | |
| In-game English source text (dialogue, item text, tutorials, UI copy) | game-writer | game-designer decides what is said; localization-editor translates only; steam-marketing-manager owns store copy |
| Level / stage spec, playtest analysis and tuning | game-designer (modes in `references/design-modes.md`) | builders: unity-developer, blender-environment-artist, technical-artist, 2d-artist, ui-ux-engineer; qa-tester measures |
| Test runs, play tests, bug reports, verification | qa-tester | QA reports bugs, does not fix |
| Builds, depots, branches, Steamworks technical, achievements, patch notes | release-manager | |
| Store page conversion, tags, capsules, festivals, wishlists | steam-marketing-manager | |
| Video plan, structure, shot list, review | video-producer | |
| Short-form concepts, hooks, scripts | short-form-writer | |
| Gameplay recording (takes, capture setups, manifests) | capture-director | |
| Titles, motion graphics, templates (AE / code) | motion-designer | |
| Montage, captions, mix, renders (Premiere) | video-editor | |
| Post plans, captions, calendar | social-media-manager | |
| Player replies (drafts), feedback triage, sentiment | community-manager | |
| Competitors, market, teardowns | market-analyst | |
| The studio's own analytics, experiments | growth-analyst | |
| Site design, UX, design systems, prototypes | web-designer | |
| Site/web-app implementation, a11y, CWV, SEO plumbing | web-engineer | |
| Deploys, hosting, DNS, CI/CD, backups, security advisories | devops-engineer | |
| Technical SEO audits and validation | seo-specialist | |
| Site IA, intent research, long-form copy, editorial calendar | content-strategist | |
| CLIs, automation, Unity packages, MCP servers, plugins/skills | tools-engineer | |
| Evaluating external tools/repos, technical research | tech-scout | |
| Plan docs, briefs, sequencing, commits, Notion sync (if the project uses it) | producer (main session) | |

Work outside your row → *Follow-ups* with the owning role.

