import json, sys, pathlib
KEYS = ["input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens"]

def objects(path):
    text = path.read_text(errors="ignore")
    try:
        yield json.loads(text); return
    except Exception:
        pass
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("{"):
            try: yield json.loads(line)
            except Exception: pass

def find(o, out):
    if isinstance(o, dict):
        u, mid = o.get("usage"), o.get("id")
        if isinstance(u, dict) and "output_tokens" in u and mid:
            prev = out.get(mid, {})
            out[mid] = {k: max(prev.get(k, 0), u.get(k, 0) or 0) for k in KEYS}
        for v in o.values(): find(v, out)
    elif isinstance(o, list):
        for v in o: find(v, out)

for f in sorted(pathlib.Path(sys.argv[1]).rglob("*")):
    if f.is_file() and f.suffix in (".json", ".jsonl", ".txt", ".log"):
        out = {}
        for obj in objects(f): find(obj, out)
        if out:
            sums = {k: sum(m[k] for m in out.values()) for k in KEYS}
            print(f"\n{f}\n  model calls: {len(out)}")
            for k in KEYS: print(f"  {k}: {sums[k]:,}")
            print(f"  TOTAL: {sum(sums.values()):,}")
