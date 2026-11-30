import argparse, json, pathlib

"""
After running every task with the oracle and with the do-nothing agent, list the usable ones.

    python3 Data/check_tasks.py --tasks tasks --oracle jobs/<oracle jobs...> --nop jobs/<nop jobs...>

Writes Data/task_list.md.
"""

def rewards(job_dirs):
    out = {}
    for job in job_dirs:
        for r in pathlib.Path(job).glob("*/result.json"):
            d = json.loads(r.read_text())
            name = pathlib.Path(str(d.get("task_name") or r.parent.name.rsplit("__", 1)[0])).name
            vr = d.get("verifier_result") or {}
            reward = (vr.get("rewards") or {}).get("reward")
            err = d.get("exception_info")
            if isinstance(err, dict):
                err = err.get("exception_type") or err.get("exception_message")
            out[name] = (reward, err)
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tasks", default="tasks")
    ap.add_argument("--oracle", nargs="+", required=True)
    ap.add_argument("--nop", nargs="+", required=True)
    ap.add_argument("--out", default=str(pathlib.Path(__file__).resolve().parent / "task_list.md"))
    a = ap.parse_args()

    oracle, nop = rewards(a.oracle), rewards(a.nop)
    tasks = pathlib.Path(a.tasks)
    usable, left_out = {}, []

    report = tasks / "conversion_report.json"
    if report.exists():
        for s in json.loads(report.read_text())["skipped"]:
            left_out.append((s["language"], s["instance_id"], "conversion: " + s["reason"]))

    for lang_dir in sorted(p for p in tasks.iterdir() if p.is_dir()):
        for task in sorted(p for p in lang_dir.iterdir() if p.is_dir()):
            n, lang = task.name, lang_dir.name
            o_rew, o_err = oracle.get(n, (None, "not run"))
            z_rew, z_err = nop.get(n, (None, "not run"))
            if o_rew is None:
                why = f"real fix: no score ({o_err})"
            elif float(o_rew) < 1:
                why = f"real fix scored {o_rew}"
            elif z_rew is None:
                why = f"no-change check: no score ({z_err})"
            elif float(z_rew) >= 1:
                why = "scored 1 with no changes"
            else:
                usable.setdefault(lang, []).append(n)
                continue
            left_out.append((lang, n, why))

    lines = ["# Usable tasks", ""]
    for lang in sorted(usable):
        lines += [f"## {lang} ({len(usable[lang])})", ""] + [f"- {n}" for n in usable[lang]] + [""]
    lines += [f"# Left out ({len(left_out)})", "", "| Language | Task | Reason |", "|---|---|---|"]
    lines += [f"| {l} | {n} | {w} |" for l, n, w in sorted(left_out)]
    pathlib.Path(a.out).write_text("\n".join(lines) + "\n")
    print(f"usable: {sum(map(len, usable.values()))}, left out: {len(left_out)} -> {a.out}")

if __name__ == "__main__":
    main()