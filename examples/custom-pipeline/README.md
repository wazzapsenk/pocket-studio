# Add your own pipeline

A pipeline is a JSON list of stages. Each stage names a role and what it waits for. `use` copies a shared stage from `pipelines/_stages.json`, and any field you add overrides it.

Put [`puzzle-level.json`](puzzle-level.json) in `plugins/pocket-studio/pipelines/`, then check it and start a job:

```
studio lint
studio job new <your project> puzzle-level "bridge" --title "The bridge level"
```

`"gate": "owner-approval"` stops the job until you say yes.
