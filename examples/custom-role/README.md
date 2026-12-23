# Add your own role

A role is one Markdown file. To use it in a single project, copy [`puzzle-designer.md`](puzzle-designer.md) to `<your project>/.claude/agents/` and restart Claude Code.
To offer it to everyone, put it in `plugins/pocket-studio/agents/`, add a row to `skills/studio-protocol/references/ownership.md`, run `studio lint` and open a pull request.

What the parts do:

- `description`: when Claude should pick this role. Include words people really type.
- "First": loads the shared rules (evidence, gates, report format), so you don't repeat them.
- "Done when": what a reviewer can check.
- "Never": the limits, and who owns the work instead.
