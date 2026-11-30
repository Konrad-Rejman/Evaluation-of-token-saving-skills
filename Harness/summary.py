import json, sys, pathlib
job = pathlib.Path(sys.argv[1])
for r in job.glob("*/result.json"):
    d = json.load(open(r))
    res = None
    for line in open(r.parent / "agent" / "claude-code.txt"):
        if '"type":"result"' in line:
            res = json.loads(line)
    mu = list(res["modelUsage"].values())[0] if res else {}
    cfg = json.dumps(d).lower()
    print("Task:          ", r.parent.name)
    print("Reward:        ", d["verifier_result"]["rewards"]["reward"] if d.get("verifier_result") else "n/a")
    print("Cost (USD):    ", mu.get("costUSD"))
    print("Fresh input:   ", mu.get("inputTokens"))
    print("Cache writes:  ", mu.get("cacheCreationInputTokens"))
    print("Cache reads:   ", mu.get("cacheReadInputTokens"))
    print("Output:        ", mu.get("outputTokens"))
    print("Thinking:      ", mu.get("thinkingTokens"))
    print("Turns:         ", res.get("num_turns") if res else None)
    for s in ["2.1.332", "reasoning_effort", "max_turns", "max_budget_usd", "disable_web_search"]:
        print(f"Setting '{s}' found in config:", s in cfg)
