# Experiment settings (same for every run)

- Harness: Harbor, agent = claude-code
- Claude Code version: 2.1.332 (installed in the task container at build time; Harbor's own install is skipped with `skip_install=true`)
- Model: claude-opus-5-5 (main); claude-sonnet-5-5 (second model, same tasks). Set with MODEL=opus|sonnet when starting run_experiment.sh
- Reasoning effort: high
- Max turns: 100
- Max budget per run: $5
- Web search: disabled (so the agent can't look up the real fix)
- Internet: off inside every task, except `api.anthropic.com` while the agent runs (`--allow-agent-host`)
- Node.js 22.12.0 in every condition's container, so all conditions have the same tools
- Fallback model: none
- Memory between runs: none
- Permission mode: bypassPermissions (safe inside Docker)
- Time limits: each task's own default (all timeout multipliers = 1.0)
- Login: one Claude subscription for every run

## The four conditions
Only the condition changes between runs.

| Condition | What's different |
|---|---|
| baseline | nothing |
| concise | system prompt gets: "Be concise and write only the code the task needs." |
| ponytail | Ponytail v5.3.3 plugin (with hooks) switched on, level `full` |
| caveman | Caveman v5.1.0 plugin (with hooks) switched on, mode `caveman` (`CAVEMAN_DEFAULT_MODE=caveman`; it is off by default in scripted runs) |

Skills are copied into the container at build time (`/opt/<skill>`) and switched on per run through Harbor's `config` option (`extraKnownMarketplaces` + `enabledPlugins`), because Harbor gives Claude Code a fresh settings folder each run.

## How to run
- `Harness/make_task_order.py`: fixed, language-balanced task order (seed 42) → `Harness/task_order.txt`
- `Harness/run_experiment.sh Harness/task_order.txt 2 1`: validity checks + all four conditions per task (2 tasks at a time, run 1)
- `Harness/collect_results.py`: one row per run → `results/results.csv`
