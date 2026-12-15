"""Collect one row per run into results/results.csv.

Reads every job folder named <condition>__<task>[__r<run>] in jobs/.
Cost and tokens come from the FINAL "result" line of agent/claude-code.txt
(modelUsage, summed over models). The earlier streaming lines undercount
output tokens, so they are never used.

Usage (from the repo folder): python3 Harness/collect_results.py
"""
import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JOBS = ROOT / "jobs"
TASKS = ROOT / "tasks"
OUT = ROOT / "results" / "results.csv"

NAME = re.compile(r"^(baseline|concise|ponytail|caveman|oracle|nop)__(.+?)(?:__m-([a-z0-9]+))?(?:__r(\d+))?$")
MARKERS = {"ponytail_marker": "PONYTAIL MODE ACTIVE", "caveman_marker": "CAVEMAN MODE ACTIVE",
           "concise_prompt": "Be concise and write only the code the task needs."}
FIELDS = ["condition", "model", "task", "language", "run", "reward", "cost_usd", "input_tokens",
          "cache_write_tokens", "cache_read_tokens", "output_tokens", "thinking_tokens",
          "turns", "duration_s", "result_subtype", "is_error", "scored",
          *MARKERS, "job"]

lang_of = {t.name: t.parent.name for t in TASKS.glob("*/*") if (t / "task.toml").exists()}


def final_result(trial):
    f = trial / "agent" / "claude-code.txt"
    res = None
    if f.exists():
        for line in f.open(errors="ignore"):
            if '"type":"result"' in line:
                try:
                    res = json.loads(line)
                except json.JSONDecodeError:
                    pass
    return res


def has_text(trial, text):
    for f in trial.rglob("*"):
        if f.is_file() and f.suffix in (".txt", ".jsonl", ".json", ".log"):
            try:
                if text in f.read_text(errors="ignore"):
                    return True
            except OSError:
                pass
    return False


rows = []
for job in sorted(p for p in JOBS.iterdir() if p.is_dir()):
    m = NAME.match(job.name)
    if not m:
        continue
    cond, task, run = m.group(1), m.group(2), m.group(4) or ""
    model = "" if cond in ("oracle", "nop") else (m.group(3) or "opus")
    for trial in sorted(p for p in job.iterdir() if p.is_dir()):
        reward_f = trial / "verifier" / "reward.txt"
        reward = reward_f.read_text().strip() if reward_f.exists() else ""
        row = {"condition": cond, "model": model, "task": task, "language": lang_of.get(task, ""), "run": run,
               "reward": reward, "scored": int(bool(reward)), "job": f"{job.name}/{trial.name}"}
        res = final_result(trial)
        if res:
            usage = (res.get("modelUsage") or {}).values()
            s = lambda k: sum((u.get(k) or 0) for u in usage)
            row.update(cost_usd=res.get("total_cost_usd"), input_tokens=s("inputTokens"),
                       cache_write_tokens=s("cacheCreationInputTokens"),
                       cache_read_tokens=s("cacheReadInputTokens"), output_tokens=s("outputTokens"),
                       thinking_tokens=s("thinkingTokens"), turns=res.get("num_turns"),
                       duration_s=round((res.get("duration_ms") or 0) / 1000, 1),
                       result_subtype=res.get("subtype"), is_error=res.get("is_error"))
        if cond not in ("oracle", "nop"):
            for k, text in MARKERS.items():
                row[k] = int(has_text(trial, text))
        rows.append(row)

OUT.parent.mkdir(exist_ok=True)
with OUT.open("w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=FIELDS)
    w.writeheader()
    w.writerows(rows)

done = {}
for r in rows:
    if r["condition"] not in ("oracle", "nop") and r["scored"]:
        k = f'{r["model"]}/{r["condition"]}'
        done[k] = done.get(k, 0) + 1
print(f"Wrote {len(rows)} rows to {OUT}")
print("Scored runs per model/condition:", dict(sorted(done.items())))
