"""Make the fixed, random, language-balanced order in which tasks are run.

Shuffles each language's tasks with a fixed seed, then takes one task from each
language in turn (round robin). Stopping after any number of tasks therefore
leaves a sample that is spread across languages, and the order can be recreated
exactly.

Usage: python3 Harness/make_task_order.py [tasks_dir] [out_file] [seed]
"""
import random
import sys
from pathlib import Path

tasks_dir = Path(sys.argv[1] if len(sys.argv) > 1 else "tasks")
out_file = Path(sys.argv[2] if len(sys.argv) > 2 else "Harness/task_order.txt")
seed = int(sys.argv[3]) if len(sys.argv) > 3 else 42

rng = random.Random(seed)
by_lang = {}
for lang_dir in sorted(p for p in tasks_dir.iterdir() if p.is_dir()):
    tasks = sorted(t.name for t in lang_dir.iterdir() if (t / "task.toml").exists())
    rng.shuffle(tasks)
    if tasks:
        by_lang[lang_dir.name] = tasks

order = []
while any(by_lang.values()):
    for lang in sorted(by_lang):
        if by_lang[lang]:
            order.append(f"{lang}/{by_lang[lang].pop(0)}")

out_file.write_text("\n".join(order) + "\n")
print(f"Wrote {len(order)} tasks to {out_file} (seed {seed})")
