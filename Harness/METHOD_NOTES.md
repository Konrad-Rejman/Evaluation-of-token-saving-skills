# Method notes (things to report in the paper)

Everything the writers need for Method, Results and Limitations. Start with the three sections below; the detailed log underneath has the reasons and evidence for each decision.

## Summary for writers (final, 13 Dec)
- **Question:** do token-saving skills (Ponytail, Caveman) make a coding agent cheaper without hurting quality, and do they beat a one-line "be concise" prompt?
- **Agent:** Claude Code 2.1.332, effort high, run through Harbor in Docker, with two models: **Claude Opus 5.5** (main) and **Claude Sonnet 5.5** (second model, same tasks). Same settings for every run (see `Harness/SETTINGS.md`).
- **Four conditions:** baseline; concise (one-line system prompt: "Be concise and write only the code the task needs."); Ponytail v5.3.3 (full); Caveman v5.1.0 (caveman mode). Skills run as full Claude Code plugins with their hooks, and activation was checked in the logs.
- **Tasks:** SWE-bench-Live MultiLang, only tasks created on or after 1 July 2026 (after the June 2026 training-data cutoff). Final languages: C, C++, C#, JavaScript. Java and Rust dropped (builds/tests can't be scored with the internet off); duckdb, codegraph and wolverine projects excluded (too slow or broken in our setup).
- **Validity checks per task:** the real fix must score 1 and doing nothing must score 0, otherwise the task is skipped.
- **Final dataset (run 1, finished 13 Dec):** 45 tasks × 4 conditions = 180 scored runs (45 per condition), 0 error runs, 0 skill-activation problems. 28 tasks passed the checks directly; 17 more are recovered flaky-test tasks (of 22 tried). By language: C 26, C++ 6, C# 6, JS 7. 30 of the 75 candidate tasks were skipped. Run 2 was not done (time); each task/condition has one run per model. **Sonnet 5.5** was then run on the same 45 tasks × 4 conditions (finished 15 Dec): 180 more runs, 360 scored runs in total.
- **Leakage controls:** the agent sees only the issue text; git history past the starting commit is removed; tests and fix are added only at scoring; web search off; no internet inside tasks except Claude's own API.
- **Measures (results/results.csv, one row per run):** pass/fail (reward), cost in USD (Claude Code's list-price figure), input / cache-write / cache-read / output / thinking tokens, turns, duration, plus skill-marker columns.

## Limitations checklist (for the paper)
1. **Two models from one family, one agent, one effort level** (Claude Opus 5.5 and Sonnet 5.5, Claude Code, high). Results may differ for other model families or agents.
2. **Small, uneven sample:** 45 tasks, of which 24 (53%) are from one C project (httrack) and 26 are C. Report per project and without httrack.
3. **Languages:** only C, C++, C# and JS. Java and Rust were dropped because their builds/tests need the internet during scoring.
4. **Many tasks skipped** by the validity checks (30 of 75 after recovery), mostly flaky or internet-dependent tests and environments that don't work in our setup.
5. **Flaky tests:** for 17 recovered tasks, 1–4 already-passing tests that fail even with the real fix were removed from grading. Report results with and without these tasks.
6. **Run-to-run noise:** one run per task per condition (run 2 wasn't done for time). Small differences between conditions may be noise; the pilot showed the same task costing $0.56 vs $0.69 on repeat.
7. **Cost is an estimate:** Claude Code's API list-price figure on a subscription, not an actual bill. Caching behaviour may differ with an API key.
8. **SWE-rebench (the "recent", possibly contaminated set) was dropped for time,** so we can't compare clean vs possibly-seen tasks.
9. **Skills tested on bug-fix/feature tasks,** not the question-answering setting some of their own benchmarks used. This is a test of how well the skills' claims carry over, not a replication.
10. **Resources:** each task ran with 1 CPU and 4 GB memory, which excluded heavy projects (e.g. duckdb).

## Analysis guide (job 5)
- **Unit:** pair the four conditions within each task (same task, same model, same run number). Only use tasks that have all four conditions. Analyse Opus (main) and Sonnet (second model) separately, then compare whether the conclusions agree; filter on the `model` column.
- **Main numbers per condition:** pass rate; total and median cost; **cost per solved task** (total cost ÷ tasks solved); tokens by type (cache reads dominate, about 90%; report the cost split, not just totals).
- **Comparisons:** each skill vs baseline, and each skill vs concise (the key question: does a skill beat one sentence of prompting?). Use paired differences per task with bootstrap confidence intervals.
- **Pass rate:** a "no significant difference" result doesn't show quality is kept; state a margin (e.g. within 5 points) or call it exploratory. McNemar for paired pass/fail.
- **Robustness:** repeat the main comparison (a) without httrack, (b) without recovered tasks. Bootstrap by project as well as by task, because tasks from one project are related.
- **Check first:** skill-marker columns must be 1 only for their own condition (ponytail_marker for ponytail, etc.); exclude rows where `scored` is 0.

# Detailed log

## Harness and settings
- Harbor runs Claude Code inside each task's Docker container; tests are scored automatically.
- Fixed for every run: Claude Code 2.1.332, model claude-opus-5-5, reasoning effort high, max 100 turns, max $5 per run, web search/fetch tools disabled, each task's default time limits.
- Reasoning effort is unset by default ("whatever Claude Code decides"), so we fixed it explicitly. Effort changes cost a lot.
- All runs use the same login (Claude subscription token). Switching login can change caching behaviour (see Cost), so it is held constant.

## Cost measurement
- Cost = Claude Code's own `costUSD` from the final result line, computed at list price (`costBasis: "list"`). On a subscription this is an API-equivalent estimate, not a charge.
- Harbor's separate per-model cost is lower (e.g. $0.454 vs $0.565 on one run). Likely because it doesn't price 1-hour cache writes at their higher rate. We use Claude Code's figure.
- Under the subscription, all cache writes were 1-hour cache writes. An API key may use different cache settings, another reason not to switch logins.

## Token measurement
- Tokens come from the final `"type":"result"` line in `agent/claude-code.txt` (`modelUsage`).
- The earlier streaming lines in that file undercount output tokens (193 vs 8,973 on one run, about 46x). Never use them.
- Harbor's `n_input_tokens` includes cache reads and cache writes; cache writes aren't reported separately in `result.json`.
- Checked: our own sum of per-call tokens from the session log matched Harbor's total exactly (499,999), so no rounding or capping.

## Early observations (one pilot task)
- About 91% of tokens were cache reads (the agent re-reading context), under 2% output. So skills that only shorten replies (Caveman) have limited room to cut cost. Output tokens cost more per token, so report the cost split by token type, not just token totals.
- The same task cost $0.56 and $0.69 on two runs (default vs high effort, 15 vs 18 turns). One run each can't separate effort from run-to-run noise, which is why run 2 repeats every condition.

## Datasets and contamination control
- Clean set: SWE-bench-Live MultiLang, tasks created on or after 1 July 2026 (model training-data cutoff: June 2026). 231 tasks: Rust 68, Java 51, C 43, C++ 34, C# 22, JS 13. Go and TypeScript had no July tasks.
- Recent set (planned, then dropped on 8 Dec for time): SWE-rebench July 2026 snapshot, 111 tasks in 5 languages; task dates 15 May to 1 July 2026, so partly before the cutoff. Only the clean set was run.

## Leakage controls (clean set)
- The agent sees only the issue text (no fix, no test names, no PR links).
- Repo starts at the base commit; git refs/tags/branches past the base commit are deleted so the fix can't be recovered from history.
- Hidden tests and the real fix are only added at scoring time.
- Internet is off in every task (`allow_internet = false`), except `api.anthropic.com` during agent execution only (`--allow-agent-host`), so Claude can reach the model API. The agent can technically reach api.anthropic.com from the shell; that address can't be used to look up fixes.
- Verified with a network-check task: `curl https://github.com` from inside the task fails (HTTP 000), both with no AI and with Claude Code running (with `--allow-agent-host api.anthropic.com`, reward 1.0, no exceptions, 1 Dec).
- Claude Code is pre-installed in each container at build time (installing at run time fails with the internet off), and Harbor's own install is skipped.

## Run design
- Scope (decided 8 Dec, because of time): clean set only. SWE-rebench was dropped and is reported as a limitation.
- Task order: shuffled within each language with a fixed seed (42), then one task per language in turn, so any stopping point gives a language-balanced sample. Saved in `Harness/task_order.txt`.
- Per task: the real fix must score 1 and doing nothing must score 0, otherwise the task is skipped. Then all 4 conditions run on it, so stopping at any time leaves a balanced set.
- The order of the 4 conditions rotates from task to task, so no condition always runs first or last (e.g. closer to a usage limit).
- Runs that crash without being scored (e.g. hitting a usage limit) are re-run; runs that finish with reward 0 are kept as failures.
- "Concise" uses the same container as baseline; the only difference is the one-line prompt added with `append_system_prompt`.
- Runs went from 8 to 12 Dec, as many tasks as time allowed.

## Pre-downloading build dependencies (8 Dec)
- With the internet off during scoring, many Rust and Java builds failed trying to download packages, so even the real fix scored 0 (e.g. 0 tests found).
- Fix for Rust: `cargo fetch` while the image is built (all crates in Cargo.lock, incl. test-only ones), then `CARGO_NET_OFFLINE=true`. Tested on prefix-dev__pixi-6518: the build now succeeds, 2,494 tests run, all fail-to-pass tests pass; 7 pass-to-pass tests still fail (probably need the internet), so that task is still skipped.
- Java: tried running the task's own Maven build once at image build time, then Maven offline mode. Still failed (plugin needed for the test step wasn't downloaded). Java (51 tasks) was dropped from the main run for time reasons. Order file: `Harness/task_order_main.txt` (task_order.txt without Java, same order).
- The pre-download step is added before the Claude Code / Node / skill steps, so all conditions of a task share it. C, C++, C# and JS tasks are unchanged.
- Early skip pattern (first ~13 tasks, before the fix): 10 skipped. About half were download failures (Rust/Java), the rest broken environments (codegraph x2 with 700+ failing tests, wolverine x2 needing services/flaky, duckdb with no report, c-ares with 4 network-dependent tests).

## Projects excluded (8 Dec, evening)
- duckdb__duckdb (20 of the 34 C++ tasks): the real-fix check produced no score (build + tests too slow for 1 CPU within the 50-min limit). Each attempt cost about an hour.
- colbymchenry__codegraph (7 C tasks): 2/2 checked tasks had 700+ already-passing tests failing inside the container (broken environment).
- jasperfx__wolverine (10 C# tasks): 2/2 checked tasks had flaky or service-dependent tests (35 then 65 failures on repeat runs).
- These are excluded up front to save run time; the real-fix check would have skipped them anyway. Main order: `Harness/task_order_main.txt` (no Java, no duckdb/codegraph/wolverine), 143 tasks, same fixed order.
- Script fix: a validity check that finishes without a score now counts as a skip (`oracle-noscore` / `nop-noscore`) instead of being re-run on every restart.
- Rust dropped (8 Dec, 21:00): after the pre-download fix, 4/4 Rust tasks still failed the real-fix check for other, task-specific reasons: gleam (2,492 fail-to-pass tests not passing), ironclaw (0 tests found), gitbutler (no score), pixi (7 internet-dependent tests). No quick common fix. Main order is now C, C++, C# and JS only: 75 tasks.
- Some skips are single flaky tests (httrack-803 and jsonata-814: 1 already-passing test failed with the real fix). Flaky tests can also turn a correct agent fix into a 0, so they add noise to pass rates. Mention this as a limitation.
- Note for limitations: xroche__httrack makes up 30 of the 43 C tasks, so results may lean on that project; check results per project.

## Wrongly skipped tasks (10 Dec)
- Overnight 9–10 Dec, Harbor stopped being able to start tasks (checks ended within seconds with no result; likely Docker stopped or the disk filled). The script counted these crashed real-fix checks as "real fix fails" and skipped about 15 tasks by mistake.
- Fix: a check that doesn't finish at all is no longer a skip. It's retried on the next start, and the script refuses to start if Docker isn't running. Wrongly skipped tasks (real-fix check with no score file) were cleared and re-checked.

## Run 1 complete (10 Dec, 16:37)
- 75 candidate tasks (C, C++, C#, JS): 28 passed both validity checks and have all four conditions (112 runs, 28 per condition); 47 skipped. Skips by language: C 26, C++ 9, C# 8, JS 8 (Java 2 and Rust 4 come from before they were dropped).
- No runs hit usage limits and no runs ended with an error result.

## Recovering tasks with flaky tests (10 Dec)
- Many skips were tasks where the real fix passed every fail-to-pass test, but a few pass-to-pass tests failed anyway: they fail in our environment even with the correct fix.
- For skipped tasks in the main order whose real-fix check had zero failing fail-to-pass tests and at most 10 failing pass-to-pass tests (and at most 5% of that task's pass-to-pass list), those specific pass-to-pass tests were removed from grading for that task. Fail-to-pass tests are never changed.
- Recovered tasks are re-checked with the same rules (real fix must score 1, doing nothing must score 0) before any Claude runs. Excluded tests per task are listed in `results/flaky_excluded.json`. Script: `Harness/recover_flaky.py`.
- Dry run 11 Dec: 22 tasks qualified, each with 1–4 failing pass-to-pass tests out of 160–2,236 (httrack 15, c-ares 3, jsonata 3, ifcopenshell 1). The 3 c-ares tasks always fail the same 4 tests (c-ares is a DNS library, so probably internet-dependent tests).
- Applied 11 Dec, 09:23: 22 tasks recovered, 41 pass-to-pass tests excluded in total (1–4 per task). Per-task list in `results/flaky_excluded.json`. Recovered tasks are then re-checked; final count depends on how many pass the real-fix and do-nothing checks again.
- Project concentration: httrack could be about half of the final sample. Report results per project, show results without httrack, and treat tasks from the same project as related (e.g. bootstrap by project) for confidence intervals.
- For the paper: "pass-to-pass tests that failed with the reference fix in our environment were excluded from grading for that task (N tasks, M tests)." Report results with and without recovered tasks as a robustness check.

## Task validity and scoring
- Score 1 only if every fail-to-pass test passes and every pass-to-pass test still passes; any crash scores 0.
- Each task must score 1 with the real fix (oracle) and 0 with no changes (nop), otherwise it is skipped. These checks run automatically before any Claude run on that task.
- Each task runs with 1 CPU and 4 GB memory; 50-minute agent and verifier time limits.
- Report how many tasks were skipped by the real-fix / do-nothing checks, and why (list in `jobs/_logs/skipped_tasks.txt`, oracle/nop rows in results.csv).
  - java/langchain4j__langchain4j-5817 (8 Dec): build fails during scoring because Maven can't download a plugin with the internet off (`PluginResolutionException`, "Could not transfer artifact"). Letting the scoring step reach the internet with `--allow-verifier-host 0.0.0.0/0` didn't help; the task's `allow_internet = false` seems to apply anyway. Likely affects most Java tasks. Pre-downloading dependencies at build time could fix it, but wasn't done for time reasons: run time, not task count, limits the sample. Report Java as under-represented or excluded.
  - cs/jasperfx__wolverine-3642 (8 Dec): build OK and the fix works, but 35 and then 65 already-passing tests failed on two scoring runs, with no network errors. Flaky tests, so skipping is correct.
  - c/colbymchenry__codegraph-1318 (8 Dec): real fix scored 0. Tests ran (2,443 found), but 736 should-already-pass tests genuinely failed inside the container (runner status "failed", error from src/index.ts), so the task's environment is broken. Not a scoring/naming bug, and not memory or time limits.

## Skills (conditions 3 and 4)
- Both are Claude Code plugins, not single skill files. Their normal install adds hooks that switch the skill on at the start of every session. Copying only SKILL.md would leave it up to Claude whether to use it, which isn't how users run them.
- The hooks need Node.js in the container. Without Node they silently do nothing, so the skill would be quietly off.
- Caveman starts OFF in scripted runs (`claude -p`, which is how Harbor runs it) unless `CAVEMAN_DEFAULT_MODE=caveman` is set. Ponytail defaults to `full`; we set `PONYTAIL_DEFAULT_MODE=full` explicitly.
- Versions: pin to tagged releases (Ponytail v5.3.3, Caveman v5.1.0 as of 1 Dec), not the main branch.
- Ponytail writes a local cost ledger by default; with no webhook set, nothing leaves the container.
- Node.js 22.12.0 is installed in every condition (including baseline and concise), so every condition has the same tools and the only difference is the skill.
- Each plugin is copied into the image while it is built, from its git tag, to `/opt/<skill>`.
- Harbor gives Claude Code a fresh settings folder (`CLAUDE_CONFIG_DIR`) for every run, so anything installed into the image's normal Claude folder is ignored. Our first attempt failed silently because of this: neither skill loaded, which the marker check caught. Fix: switch the plugin on per run with Harbor's `config` option (passed as `--settings`), using `extraKnownMarketplaces` (a local directory, no internet) and `enabledPlugins`.
- Verified 8 Dec on the network-check task: Ponytail 5.3.3 and Caveman 5.1.0 appear in Claude Code's loaded plugins, each marker appears, Caveman reports "Caveman mode: caveman", and the internet stays blocked.
- The hooks make no network calls (they only start Node itself), so they work with the internet off.
- Activation check: each hook injects a marker into the session ("PONYTAIL MODE ACTIVE" / "CAVEMAN MODE ACTIVE"). Check every skill run's logs for its marker, and that baseline runs have neither.

## Second model: Sonnet 5.5 (started 14 Dec)
- Same 45 tasks, same four conditions and settings, with `claude-sonnet-5-5` instead of Opus. Validity checks don't depend on the model, so they weren't repeated.
- Finished 15 Dec, 05:16: all 45 tasks × 4 conditions (180 runs). Started with `MODEL=sonnet Harness/run_experiment.sh ...`. Sonnet runs are named `<condition>__<task>__m-sonnet__r1`, and results.csv has a `model` column (opus / sonnet).
- Purpose: check whether the conclusions hold on a second, cheaper model (secondary result; Opus is the main one). Hard stop on the morning of 16 Dec; report however many tasks finished all four conditions.

## Final counts (13 Dec)
- Run 1 complete: 45 tasks, 180 scored runs (45 per condition), 0 error runs, 0 skill-marker problems.
- Recovered flaky-test tasks: 22 tried, 17 passed their re-check and finished; 5 failed the re-check and stayed skipped.
- Finished tasks by language: C 26, C++ 6, C# 6, JS 7. httrack: 24 of 45.
- Skipped: 30 of the 75 candidate tasks.
- Run 2: not done; all runs stopped 13 Dec so the week goes to analysis and writing.

## Licences
- Caveman, Ponytail and SWE-bench-Live licences are included in `Licences/`.
