#!/bin/bash
# Run the experiment: for each task (in the fixed order), check the task is
# valid, then run all four conditions on it.
#
# Usage (from the repo folder):
#   Harness/run_experiment.sh <task_order_file> [parallel_tasks] [run_number]
#   e.g. Harness/run_experiment.sh Harness/task_order.txt 2 1
#
# - Validity checks per task: the real fix must score 1 (oracle) and doing
#   nothing must score 0 (nop). Tasks that fail either are skipped.
# - Each task runs all 4 conditions before it counts as done, so stopping at
#   any point leaves a balanced set of results.
# - The order of the 4 conditions rotates from task to task, so no condition
#   always runs first or last.
# - Safe to stop (Ctrl+C) and restart: finished runs are skipped; runs that
#   crashed without being scored (e.g. hit a usage limit) are run again.
set -uo pipefail

ORDER_FILE="$1"
PARALLEL="${2:-2}"
RUN="${3:-1}"

export ROOT="$(cd "$(dirname "$0")/.." && pwd)"
export VAR="$HOME/cs5063/variants"
export RUN
export PROMPT="Be concise and write only the code the task needs."
# Model: MODEL=opus (default) or MODEL=sonnet. Opus runs keep their original names;
# other models get "__m-<model>" in the run name so results never clash.
export MODEL="${MODEL:-opus}"
case "$MODEL" in
  opus)   export MODEL_ID="anthropic/claude-opus-5-5";   export MTAG="" ;;
  sonnet) export MODEL_ID="anthropic/claude-sonnet-5-5"; export MTAG="__m-sonnet" ;;
  *) echo "Error: MODEL must be opus or sonnet"; exit 1 ;;
esac
echo "Model: $MODEL_ID"

[ -n "${CLAUDE_CODE_OAUTH_TOKEN:-}" ] || { echo "Error: CLAUDE_CODE_OAUTH_TOKEN is not set"; exit 1; }
[ -f "$ORDER_FILE" ] || { echo "Error: $ORDER_FILE not found"; exit 1; }
docker info > /dev/null 2>&1 || { echo "Error: Docker isn't running. Start Docker Desktop and try again."; exit 1; }
mkdir -p "$ROOT/jobs/_logs"
cd "$ROOT"

do_task() {
  local idx="$1" t="$2"
  local id; id="$(basename "$t")"

  # Has this job already been scored? (the verifier wrote a reward)
  scored()     { ls "$ROOT/jobs/$1"/*/verifier/reward.txt >/dev/null 2>&1; }
  reward_is()  { local r; r="$(cat "$ROOT/jobs/$1"/*/verifier/reward.txt 2>/dev/null | head -1)";
                 [ -n "$r" ] && awk -v r="$r" -v w="$2" 'BEGIN{exit !(r+0==w+0)}'; }
  run_job() {
    local name="$1"; shift
    scored "$name" && return 0
    rm -rf "$ROOT/jobs/$name"
    echo "$(date '+%F %T') start $name"
    harbor run --job-name "$name" "$@" >> "$ROOT/jobs/_logs/$name.log" 2>&1
    echo "$(date '+%F %T') end   $name (reward: $(cat "$ROOT/jobs/$name"/*/verifier/reward.txt 2>/dev/null | head -1))"
  }

  # Build the three task versions (concise uses the baseline version)
  for v in baseline ponytail caveman; do
    [ -d "$VAR/$v/$t" ] || "$ROOT/Harness/make_variant.sh" "$ROOT/tasks/$t" "$VAR/$v/$t" "$v" > /dev/null \
      || { echo "SKIP $t: could not make $v version"; return; }
  done

  # A check that finished (Harbor wrote result.json) but produced no score means the
  # task can't be scored here (e.g. build too slow): skip it, don't re-run it.
  noscore() { [ -f "$ROOT/jobs/$1/result.json" ] && ! scored "$1"; }
  skip() { grep -qx "$t $1" "$ROOT/jobs/_logs/skipped_tasks.txt" 2>/dev/null || echo "$t $1" >> "$ROOT/jobs/_logs/skipped_tasks.txt"; echo "SKIP $t: $2"; }

  # Validity checks (no AI, no cost)
  noscore "oracle__$id" && { skip oracle-noscore "real-fix check finished without a score"; return; }
  run_job "oracle__$id" -p "$VAR/baseline/$t" -a oracle -n 1
  noscore "oracle__$id" && { skip oracle-noscore "real-fix check finished without a score"; return; }
  # Harbor didn't finish at all (e.g. Docker not running): don't skip, retry on the next start
  scored "oracle__$id" || { echo "RETRY LATER $t: real-fix check did not finish (is Docker running?)"; return; }
  reward_is "oracle__$id" 1 || { grep -qx "$t oracle" "$ROOT/jobs/_logs/skipped_tasks.txt" 2>/dev/null || echo "$t oracle" >> "$ROOT/jobs/_logs/skipped_tasks.txt"; echo "SKIP $t: real fix does not score 1"; return; }
  noscore "nop__$id" && { skip nop-noscore "do-nothing check finished without a score"; return; }
  run_job "nop__$id" -p "$VAR/baseline/$t" -a nop -n 1
  noscore "nop__$id" && { skip nop-noscore "do-nothing check finished without a score"; return; }
  scored "nop__$id" || { echo "RETRY LATER $t: do-nothing check did not finish (is Docker running?)"; return; }
  reward_is "nop__$id" 0 || { grep -qx "$t nop" "$ROOT/jobs/_logs/skipped_tasks.txt" 2>/dev/null || echo "$t nop" >> "$ROOT/jobs/_logs/skipped_tasks.txt"; echo "SKIP $t: doing nothing does not score 0"; return; }

  # The four conditions, in an order that rotates from task to task
  local conds=(baseline concise ponytail caveman)
  local off=$(( idx % 4 ))
  for k in 0 1 2 3; do
    local c="${conds[$(( (k + off) % 4 ))]}"
    local v="$c"; [ "$c" = concise ] && v=baseline
    local extra=()
    case "$c" in
      concise)  extra=(--ak "append_system_prompt=$PROMPT") ;;
      ponytail|caveman)
        # Harbor gives Claude Code a fresh settings folder every run, so the plugin
        # (already in the container at /opt/<skill>) is switched on via --settings.
        extra=(--ak "config={\"extraKnownMarketplaces\":{\"$c\":{\"source\":{\"source\":\"directory\",\"path\":\"/opt/$c\"}}},\"enabledPlugins\":{\"$c@$c\":true}}") ;;
    esac
    run_job "${c}__${id}${MTAG}__r${RUN}" -p "$VAR/$v/$t" -n 1 \
      -a claude-code -m "$MODEL_ID" \
      --ae "CLAUDE_CODE_OAUTH_TOKEN=$CLAUDE_CODE_OAUTH_TOKEN" \
      --allow-agent-host api.anthropic.com \
      --ak skip_install=true --ak reasoning_effort=high \
      --ak max_turns=100 --ak max_budget_usd=5 --ak disable_web_search=true \
      "${extra[@]}"
  done
  echo "$(date '+%F %T') DONE $t"
}
export -f do_task

grep -v '^\s*$' "$ORDER_FILE" | nl -ba -w1 -s' ' \
  | xargs -P "$PARALLEL" -L 1 bash -c 'do_task "$@"' _
