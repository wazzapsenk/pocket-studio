# Contributing

Thanks for helping. Small, focused pull requests are the easiest to review.

## Try your change

```
claude --plugin-dir plugins/pocket-studio
python -m unittest discover -s tests -p "test_*.py"
python plugins/pocket-studio/scripts/studio.py lint
```

`lint` checks every role, skill and pipeline. Warnings about skills "not found on disk" are optional plugins you don't have.

## What makes a good change

- **Roles** (`plugins/pocket-studio/agents/`): one owner per area. If a job already has an owner, improve that role. Say what the role refuses to do. Start from
  [`examples/custom-role`](examples/custom-role).
- **Pipelines** (`plugins/pocket-studio/pipelines/`): reuse stages from `_stages.json`. Start from [`examples/custom-pipeline`](examples/custom-pipeline).
- **Dependencies**: the CLI uses only Python's standard library. A new tool must be optional, with a free fallback.
- **Safety gates**: publishing, spending and deleting always ask first. Don't loosen a gate without a test and a reason.
- **Tests**: a behaviour change in `scripts/` needs a test in `tests/`.
- **Evidence**: for work you can see, add a screenshot or a short clip to the pull request.

Report strings such as `## Evidence` and `Status: DONE` are read by code. Change both sides together.

## Bugs

Open an issue with what you typed, what happened, what you expected, your OS and your Claude Code version. Remove private paths and keys from logs.
