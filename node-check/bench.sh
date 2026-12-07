#!/usr/bin/env bash
# Run the node check load against ENDPOINT_URL, then print a table.
# Load: prompts of 16,000 tokens, answers of 800 tokens, at 1, 2, 4, 8, 16 and 32 at once.
# The endpoint can be the local Docker server, a Kubernetes Service, or a gateway.
#   bash node-check/bench.sh
set -euo pipefail
. "$(dirname "$0")/../lib/sources.sh"

CONCURRENCY="${CONCURRENCY:-1 2 4 8 16 32}"
OUT="${OUT:-$(pwd)/results}"
mkdir -p "$OUT"

curl -sf "$ENDPOINT_URL/v1/models" >/dev/null ||
  { echo "no answer from $ENDPOINT_URL/v1/models: start the server first"; exit 2; }

for c in $CONCURRENCY; do
  f="agent-c$c.json"
  if [ -f "$OUT/$f" ]; then echo "skip $f (already done)"; continue; fi
  n=$(( c * 16 < 48 ? 48 : c * 16 ))
  echo "== $c at once, $n requests"
  docker run --rm --network host \
    -v "$MODEL_PATH:/models/model:ro" -v "$OUT:/out" \
    -e HF_HUB_OFFLINE=1 --entrypoint vllm "$IMAGE_VLLM" bench serve \
    --backend openai --base-url "$ENDPOINT_URL" --model "$SERVED_NAME" \
    --tokenizer /models/model --tokenizer-mode mistral --trust-remote-code \
    --dataset-name random --random-input-len 16000 --random-output-len 800 \
    --random-prefix-len 0 \
    --num-prompts "$n" --max-concurrency "$c" --seed 0 \
    --save-result --result-dir /out --result-filename "$f"
done

python3 "$(dirname "$0")/table.py" "$OUT"
