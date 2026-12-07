#!/usr/bin/env bash
# Run the node check load against the server started by serve.sh, then print a table.
# Load: prompts of 16,000 tokens, answers of 800 tokens, at 1, 2, 4, 8, 16 and 32 requests at once.
set -euo pipefail

# ---- settings (keep the same values as serve.sh) -------------------------------------------
IMAGE="vllm/vllm-openai:v0.32.0"
MODEL_PATH="/data/models/Devstral-Small-2-24B-Instruct-2512"
PORT=8000
CONCURRENCY="1 2 4 8 16 32"
OUT="$(pwd)/results"
# -------------------------------------------------------------------------------------------

mkdir -p "$OUT"
curl -sf "http://127.0.0.1:$PORT/health" >/dev/null || { echo "server not ready: run serve.sh first"; exit 2; }

for c in $CONCURRENCY; do
  f="agent-c$c.json"
  if [ -f "$OUT/$f" ]; then echo "skip $f (already done)"; continue; fi
  n=$(( c * 16 < 48 ? 48 : c * 16 ))
  echo "== $c at once, $n requests"
  docker run --rm --network host \
    -v "$MODEL_PATH:/models/devstral:ro" -v "$OUT:/out" \
    -e HF_HUB_OFFLINE=1 --entrypoint vllm "$IMAGE" bench serve \
    --backend openai --base-url "http://127.0.0.1:$PORT" --model devstral-small-2 \
    --tokenizer /models/devstral --tokenizer-mode mistral --trust-remote-code \
    --dataset-name random --random-input-len 16000 --random-output-len 800 \
    --random-prefix-len 0 \
    --num-prompts "$n" --max-concurrency "$c" --seed 0 \
    --save-result --result-dir /out --result-filename "$f"
done

python3 - "$OUT" <<'PY'
import glob, json, re, sys
out = sys.argv[1]
rows = []
for p in glob.glob(out + "/agent-c*.json"):
    c = int(re.search(r"agent-c(\d+)\.json", p).group(1))
    d = json.load(open(p))
    rows.append((c, d.get("output_throughput", 0), d.get("median_ttft_ms", 0),
                 d.get("p99_ttft_ms", 0), d.get("completed", 0), d.get("failed", 0)))
print()
print("| at once | output tokens/s | first token, median s | first token, 99% s | done | failed |")
print("|---|---|---|---|---|---|")
for c, tps, t50, t99, ok, bad in sorted(rows):
    print("| %d | %.0f | %.1f | %.1f | %d | %d |" % (c, tps, t50 / 1000, t99 / 1000, ok, bad))
if any(r[5] for r in rows):
    print("\nSome requests failed: the figures above are not valid until that is fixed.")
PY
