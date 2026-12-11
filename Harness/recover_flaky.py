"""Recover tasks that were skipped only because of a few flaky tests.

A skipped task qualifies if, when the real fix was applied (oracle check):
  - every FAIL_TO_PASS test passed (the fix itself worked), and
  - only a few PASS_TO_PASS tests failed: at most MAX_FAIL tests and at most
    MAX_SHARE of that task's PASS_TO_PASS list.
Those PASS_TO_PASS tests fail in our environment even with the correct fix,
so they say nothing about a solution. For qualifying tasks this script
removes exactly those tests from PASS_TO_PASS (FAIL_TO_PASS is untouched),
records them in results/flaky_excluded.json, and clears the task's checks so
run_experiment.sh re-checks it (real fix must still score 1, doing nothing 0).

Usage (from the repo folder):
  python3 Harness/recover_flaky.py            # dry run: only lists what it would do
  python3 Harness/recover_flaky.py --apply    # make the changes
"""
import glob
import json
import os
import shutil
import subprocess
import sys

MAX_FAIL = 10
MAX_SHARE = 0.05
APPLY = "--apply" in sys.argv

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VAR = os.path.expanduser("~/cs5063/variants")
SKIPPED = os.path.join(ROOT, "jobs/_logs/skipped_tasks.txt")
ORDER = os.path.join(ROOT, "Harness/task_order_main.txt")
RECORD = os.path.join(ROOT, "results/flaky_excluded.json")

order = {l.strip() for l in open(ORDER) if l.strip()}
skips = [l.split() for l in open(SKIPPED) if l.strip()]
record = json.load(open(RECORD)) if os.path.exists(RECORD) else {}

recover, keep_lines = [], []
print(f"{'task':45} {'P2P failing':>11} {'of P2P':>7}  decision")
for t, why in skips:
    line = f"{t} {why}"
    if why != "oracle" or t not in order:
        keep_lines.append(line)
        continue
    tid = os.path.basename(t)
    reports = glob.glob(os.path.join(ROOT, f"jobs/oracle__{tid}/*/verifier/report.json"))
    cfg_path = os.path.join(ROOT, "tasks", t, "tests", "config.json")
    if not reports or not os.path.exists(cfg_path):
        keep_lines.append(line)
        continue
    rep = json.load(open(reports[0]))
    cfg = json.load(open(cfg_path))
    bad_f2p = rep.get("FAIL_TO_PASS_not_passing")
    bad_p2p = rep.get("PASS_TO_PASS_not_passing")
    n_p2p = len(cfg["PASS_TO_PASS"])
    ok = (bad_f2p == [] and isinstance(bad_p2p, list) and rep.get("tests_found_in_log", 0) > 0
          and 1 <= len(bad_p2p) <= MAX_FAIL and len(bad_p2p) <= MAX_SHARE * n_p2p)
    n_bad = len(bad_p2p) if isinstance(bad_p2p, list) else "?"
    print(f"{t:45} {n_bad:>11} {n_p2p:>7}  {'RECOVER' if ok else 'keep skipped'}")
    if ok:
        recover.append((t, tid, bad_p2p))
    else:
        keep_lines.append(line)

print(f"\n{len(recover)} task(s) qualify.")
if not APPLY:
    print("Dry run only. Run again with --apply to make the changes.")
    sys.exit(0)

for t, tid, bad_p2p in recover:
    for v in ("baseline", "ponytail", "caveman"):
        vdir = os.path.join(VAR, v, t)
        if not os.path.isdir(vdir):
            subprocess.run([os.path.join(ROOT, "Harness/make_variant.sh"),
                            os.path.join(ROOT, "tasks", t), vdir, v], check=True,
                           stdout=subprocess.DEVNULL)
        p = os.path.join(vdir, "tests", "config.json")
        cfg = json.load(open(p))
        cfg["PASS_TO_PASS"] = [x for x in cfg["PASS_TO_PASS"] if x not in set(bad_p2p)]
        cfg["excluded_flaky_pass_to_pass"] = bad_p2p
        json.dump(cfg, open(p, "w"), indent=2)
    for job in (f"oracle__{tid}", f"nop__{tid}"):
        shutil.rmtree(os.path.join(ROOT, "jobs", job), ignore_errors=True)
    record[t] = bad_p2p
    print(f"recovered {t}: excluded {len(bad_p2p)} PASS_TO_PASS test(s)")

os.makedirs(os.path.dirname(RECORD), exist_ok=True)
json.dump(record, open(RECORD, "w"), indent=2)
shutil.copy(SKIPPED, SKIPPED + ".before_recovery")
open(SKIPPED, "w").write("".join(l + "\n" for l in keep_lines))
print(f"\nUpdated skipped list ({len(keep_lines)} left), backup in skipped_tasks.txt.before_recovery")
print(f"Excluded tests recorded in {RECORD}")
print("Next: run Harness/run_experiment.sh Harness/task_order_main.txt 3 1 to re-check them.")
