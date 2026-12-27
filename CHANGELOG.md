# Changelog

## 0.3.1

- **Store pages**: the audit now checks first whether another game already uses the same name, and where the game shows up in store search.

## 0.3.0

- **Store pages for mobile too**: the new `store-page` skill writes and audits Google Play and App Store pages, and audits Steam pages: text, search words, icon, screenshots, A/B tests and rating prompts. The `steam-marketing-manager` role runs it. Drafts only; you publish.

## 0.2.1

- **Unity connection on a new computer**: a new project now switches MCP for Unity to the mode Claude Code is registered with. Before, the Editor could stay unreachable.
- **New project**: the package step no longer gives up when Unity reloads while a package is still downloading.

## 0.2.0

- **Hooks run only in game projects.** The safety questions and the session note now stay silent in every other folder.
- **More protection**: asks before deleting `Assets`, `ProjectSettings`, `Packages`, `Docs` or `.git`, and before `git reset --hard`, `git clean -f` and `git checkout -- .`.
- **Hooks start with `python3`** where there is no `python` command.
- **Focused on games**: removed the web-designer, web-engineer, devops-engineer, seo-specialist and content-strategist roles, the `seo` and `website` pipelines and the web rules. 28 roles and 8 pipelines remain.
- `studio home` prints the data folder, so concepts are saved there and not in whatever folder is open.
- A new project's test scene has a floor, and no longer reports a missing environment pack you never chose.
- Real example: [Light Shy](examples/light-shy), from two messages to a design.
- New guides: [optional tools](docs/OPTIONAL_TOOLS.md) and [usage and cost](docs/USAGE_AND_COST.md).

## 0.1.0

First public release.
