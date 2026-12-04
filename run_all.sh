#!/usr/bin/env bash
# Runs the whole benchmark sequentially. About 2 hours on an 8 GB laptop GPU with Inkling-2 Mini.
#
# Environment (all optional):
#   LLM_BASE_URL  server URL incl. /v1           (default http://127.0.0.1:8080/v1)
#   LLM_MODEL     model name, for Ollama / LM Studio / vLLM
#   LLM_EFFORT    effort for tests 1-4            (default high; "off" for models other than Inkling)
#   SWEEP         extra efforts for test 1        (default "none low medium"; empty to skip)
#   RESULTS_DIR   output folder                   (default ./results)
#   SKIP_PERF=1   skip the speed tests
set -u
cd "$(dirname "$0")"
EFFORT="${LLM_EFFORT:-high}"
if [ "$EFFORT" = off ]; then SWEEP="${SWEEP-}"; else SWEEP="${SWEEP-none low medium}"; fi
OUT="${RESULTS_DIR:-results}"
mkdir -p "$OUT"

step() { echo "[$(date +%H:%M:%S)] $*"; }

step "test 1 - functions (effort $EFFORT)";  python3 harness/run_t1.py "$EFFORT" --jobs 2 > "$OUT/t1_$EFFORT.log" 2>&1
step "test 2 - bug fixing";                 python3 harness/run_t2.py "$EFFORT" > "$OUT/t2_$EFFORT.log" 2>&1
step "test 3 - multi-file feature";         python3 harness/run_t3.py "$EFFORT" > "$OUT/t3_$EFFORT.log" 2>&1
step "test 4 - polyglot";                   python3 harness/run_t4.py "$EFFORT" > "$OUT/t4_$EFFORT.log" 2>&1
for e in $SWEEP; do
  step "test 1 - functions (effort $e)";    python3 harness/run_t1.py "$e" --jobs 2 > "$OUT/t1_$e.log" 2>&1
done
if [ "${SKIP_PERF:-0}" != 1 ]; then
  step "test 5 - speed";                    python3 harness/run_t5_perf.py > "$OUT/t5_perf.log" 2>&1
  step "test 5 - long-context needle";      python3 harness/run_t5_needle.py > "$OUT/t5_needle.log" 2>&1
fi
python3 harness/summary.py
