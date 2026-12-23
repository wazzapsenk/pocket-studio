---
paths: ["src/**", "tests/**", "scripts/**", "Editor/**", "Runtime/**", "**/*.py", "**/*.ts", "**/*.cs", "pyproject.toml", "package.json"]
---
# Developer tools and MCP servers (Pocket Studio rule)

- Public tools: code, comments, identifiers, commits and docs in
  English; local-only files stay out of commits (`.git/info/exclude`).
- Anything that writes to an external service (Steamworks, stores, APIs) is a dry run by default; a real
  write needs explicit user confirmation in the tool's own flow.
- Never log, print or commit credentials, cookies, tokens or session data; fixtures are scrubbed.
- Logic changes come with tests; run the repo's test, lint and type-check commands before calling work done.
- Minimal, pinned dependencies; a new dependency is an owner decision.
- When a change adds a capability the studio roles could use, note it as "agent update" under *Follow-ups*.
