import argparse, json, pathlib, re, shlex, shutil

"""
Turn SWE-bench-Live MultiLang tasks (Data/*.jsonl) into Harbor task folders.

    python3 Data/harbor_create_tasks.py --out tasks --template Data/task_template.toml

Writes tasks/<language>/<task-name>/ and tasks/conversion_report.json.
"""

DATA_DIR = pathlib.Path(__file__).resolve().parent

DEFAULT_TOML = """version = "1.0"

[metadata]
category = "swe-bench-live-multilang"
tags = ["@LANG@"]
"""

DOCKERFILE = """FROM @IMAGE@
WORKDIR @REPO@

# The grader is a small Python script, so make sure python3 exists.
RUN command -v python3 >/dev/null 2>&1 \\
 || (apt-get update && apt-get install -y --no-install-recommends python3 && rm -rf /var/lib/apt/lists/*) \\
 || apk add --no-cache python3 \\
 || yum install -y python3 \\
 || dnf install -y python3

# Remove anything in git that points past the base commit (so the real fix can't be found).
RUN git config --global --add safe.directory '*'; \\
    cd @REPO@ && { \\
      git remote | xargs -r -n1 git remote remove; \\
      git tag --no-merged HEAD | xargs -r git tag -d; \\
      git branch --no-merged HEAD --format='%(refname:short)' | xargs -r git branch -D; \\
      git stash clear; \\
      git reflog expire --expire=now --all; \\
      git gc --prune=now --quiet; \\
    }; true
"""

TEST_SH = """#!/bin/bash
# Runs only at scoring time. Writes 1 or 0 to /logs/verifier/reward.txt.
HERE="$(cd "$(dirname "$0")" && pwd)"
LOGS=/logs/verifier
mkdir -p "$LOGS"
echo 0 > "$LOGS/reward.txt"            # default to 0, so any crash scores 0
cd @REPO@ || exit 0
git config --global --add safe.directory '*' 2>/dev/null

# 1. Put the files the hidden tests touch back to the base commit (undoes any edits to them)
for f in @FILES@; do
  if git cat-file -e @BASE@:"$f" 2>/dev/null; then
    git checkout @BASE@ -- "$f"
  else
    rm -rf -- "$f"
  fi
done

# 2. Add the hidden tests
if ! git apply -v "$HERE/test.patch" > "$LOGS/apply_test_patch.log" 2>&1; then
  patch -p1 --forward --batch < "$HERE/test.patch" >> "$LOGS/apply_test_patch.log" 2>&1 \\
    || { echo "could not apply test patch"; exit 0; }
fi

# 3. Rebuild, run the tests, collect the output
bash "$HERE/rebuild.sh"   > "$LOGS/rebuild.log"     2>&1
bash "$HERE/run_tests.sh" > "$LOGS/test_run.log"    2>&1
bash "$HERE/print.sh"     > "$LOGS/test_output.log" 2>&1

# 4. Grade (writes 1 only if every required test passes)
python3 "$HERE/grade.py" "$LOGS" "$HERE/config.json"
exit 0
"""

GRADE_PY = '''import json, pathlib, sys
logs, cfg = pathlib.Path(sys.argv[1]), json.load(open(sys.argv[2]))
log = (logs / "test_output.log").read_text(errors="replace")
if not cfg["has_print_cmds"] or not log.strip():
    log = (logs / "test_run.log").read_text(errors="replace")
reward, report = 0, {}
try:
    ns = {}
    exec(cfg["log_parser"], ns)
    status = ns["parser"](log)
    ok = lambda t: "pass" in str(status.get(t, "missing")).lower()
    bad_f2p = [t for t in cfg["FAIL_TO_PASS"] if not ok(t)]
    bad_p2p = [t for t in cfg["PASS_TO_PASS"] if not ok(t)]
    reward = int(len(cfg["FAIL_TO_PASS"]) > 0 and not bad_f2p and not bad_p2p)
    report = {"tests_found_in_log": len(status),
              "FAIL_TO_PASS_not_passing": bad_f2p,
              "PASS_TO_PASS_not_passing": bad_p2p}
except Exception as e:
    report = {"grader_error": repr(e)}
(logs / "report.json").write_text(json.dumps(report, indent=2))
(logs / "reward.txt").write_text(f"{reward}\\n")
'''

SOLVE_SH = """#!/bin/bash
# Oracle: applies the real human fix.
HERE="$(cd "$(dirname "$0")" && pwd)"
cd @REPO@
git apply -v "$HERE/fix.patch" || patch -p1 --forward --batch < "$HERE/fix.patch"
"""

def as_list(v):
    if v is None:
        return []
    if isinstance(v, str):
        v = v.strip()
        if not v:
            return []
        try:
            x = json.loads(v)
            return x if isinstance(x, list) else [v]
        except json.JSONDecodeError:
            return [v]
    return list(v)

def files_in_patch(patch):
    names = set()
    for a, b in re.findall(r"^diff --git a/(\S+) b/(\S+)\s*$", patch, re.M):
        names.update([a, b])
    return sorted(names)

def write(path, text, executable=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    if text and not text.endswith("\n"):
        text += "\n"
    with open(path, "w", newline="\n", encoding="utf-8") as f:
        f.write(text)
    if executable:
        path.chmod(0o755)

def problem(t):
    """Reason a task can't be converted, or None."""
    for key in ["instance_id", "docker_image", "base_commit", "patch",
                "test_patch", "problem_statement"]:
        if not t.get(key):
            return f"missing {key}"
    if not as_list(t.get("FAIL_TO_PASS")):
        return "no FAIL_TO_PASS tests"
    if not as_list(t.get("test_cmds")):
        return "no test command"
    if "def parser" not in (t.get("log_parser") or ""):
        return "log_parser is not Python code with a parser() function"
    return None

def make_task(d, t, lang, template, repo):
    if d.exists():
        shutil.rmtree(d)
    q = shlex.quote
    write(d / "instruction.md", t["problem_statement"].strip())
    write(d / "task.toml", (template or DEFAULT_TOML)
          .replace("@NAME@", f"swe-bench-live/{d.name}").replace("@LANG@", lang))
    write(d / "environment" / "Dockerfile",
          DOCKERFILE.replace("@IMAGE@", t["docker_image"]).replace("@REPO@", repo))

    tests = d / "tests"
    write(tests / "test.patch", t["test_patch"])
    write(tests / "test.sh",
          TEST_SH.replace("@REPO@", q(repo))
                 .replace("@BASE@", q(t["base_commit"]))
                 .replace("@FILES@", " ".join(q(f) for f in files_in_patch(t["test_patch"]))),
          executable=True)
    for fname, key in [("rebuild.sh", "rebuild_cmds"),
                       ("run_tests.sh", "test_cmds"),
                       ("print.sh", "print_cmds")]:
        write(tests / fname, f"#!/bin/bash\ncd {q(repo)}\n" + "\n".join(as_list(t.get(key))),
              executable=True)
    write(tests / "grade.py", GRADE_PY)
    write(tests / "config.json", json.dumps({
        "instance_id": t["instance_id"],
        "FAIL_TO_PASS": as_list(t.get("FAIL_TO_PASS")),
        "PASS_TO_PASS": as_list(t.get("PASS_TO_PASS")),
        "has_print_cmds": bool(as_list(t.get("print_cmds"))),
        "log_parser": t["log_parser"],
    }, indent=2))

    write(d / "solution" / "solve.sh", SOLVE_SH.replace("@REPO@", q(repo)), executable=True)
    write(d / "solution" / "fix.patch", t["patch"])

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="tasks")
    ap.add_argument("--template", help="task.toml copied from the working example task")
    ap.add_argument("--repo-dir", default="/testbed", help="where the code lives in the images")
    ap.add_argument("--languages", nargs="*", help="e.g. c rust (default: all)")
    args = ap.parse_args()

    out = pathlib.Path(args.out)
    template = pathlib.Path(args.template).read_text() if args.template else None
    report = {"converted": {}, "skipped": []}

    for jsonl in sorted(DATA_DIR.glob("*.jsonl")):
        lang = jsonl.stem
        if args.languages and lang not in args.languages:
            continue
        for line in jsonl.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            t = json.loads(line)
            reason = problem(t)
            if reason:
                report["skipped"].append({"language": lang,
                                          "instance_id": t.get("instance_id", "?"),
                                          "reason": reason})
                continue
            name = re.sub(r"[^a-z0-9._-]+", "-", t["instance_id"].lower())
            make_task(out / lang / name, t, lang, template, args.repo_dir)
            report["converted"].setdefault(lang, []).append(name)

    write(out / "conversion_report.json", json.dumps(report, indent=2))
    for lang, names in report["converted"].items():
        print(f"{lang}: {len(names)} tasks")
    print(f"skipped at conversion: {len(report['skipped'])} (see {out}/conversion_report.json)")

if __name__ == "__main__":
    main()