# Method notes (things to report in the paper)

Running list of setup decisions, checks and caveats. Goes into Setup / Limitations.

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
- The same task cost $0.56 and $0.69 on two runs (default vs high effort, 15 vs 18 turns). One run each can't separate effort from run-to-run noise, which motivates 3 runs per task.

## Datasets and contamination control
- Clean set: SWE-bench-Live MultiLang, tasks created on or after 1 July 2026 (model training-data cutoff: June 2026). 231 tasks: Rust 68, Java 51, C 43, C++ 34, C# 22, JS 13. Go and TypeScript had no July tasks.
- Recent set: SWE-rebench July 2026 snapshot, 111 tasks in 5 languages; task dates 15 May to 1 July 2026, so partly before the cutoff.
- Results reported per set, to check whether possible contamination changes conclusions.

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

## Task validity and scoring
- Score 1 only if every fail-to-pass test passes and every pass-to-pass test still passes; any crash scores 0.
- Each task should score 1 with the real fix (oracle) and 0 with no changes (nop). Checked on one task so far; results for all 231 pending.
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

## Open items (resolve or report as limitations)
- Oracle/nop results for all 231 clean-set tasks.
- Whether 1 CPU / 4 GB causes build failures or timeouts on large C++/Rust tasks.
- Claude Code is installed with its standalone installer (no Node.js). Check it builds in every task image (some may lack curl or use a different Linux).
- SWE-rebench tasks may differ from clean-set tasks (internet access, how Claude Code is installed). Harmonise, or report the difference.

## Licences
- Caveman, Ponytail and SWE-bench-Live licences are included in `Licences/`.
