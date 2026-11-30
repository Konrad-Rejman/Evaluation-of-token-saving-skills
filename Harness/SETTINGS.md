# Experiment settings (same for every run)

- Harness: Harbor, agent = claude-code
- Claude Code version: 2.1.332
- Model: claude-opus-5-5
- Reasoning effort: high
- Max turns: 100
- Max budget per run: $5
- Web search: disabled (so the agent can't look up the real fix)
- Fallback model: none
- Memory between runs: none
- Permission mode: bypassPermissions (safe inside Docker)
- Time limits: each task's own default (all timeout multipliers = 1.0)
- Login: Claude subscription (same for every run)

Only thing that changes between runs: the condition
(normal / "be concise" prompt / Caveman / Ponytail).
