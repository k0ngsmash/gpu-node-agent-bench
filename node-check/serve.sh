#!/usr/bin/env bash
# Start the model server for the node check with Docker. Settings come from sources.env.
#   bash node-check/serve.sh
set -euo pipefail
. "$(dirname "$0")/../lib/sources.sh"

# Tested values. Change only if the card is smaller than 96 GB.
MAX_MODEL_LEN="${MAX_MODEL_LEN:-131072}"
GPU_UTIL="${GPU_UTIL:-0.90}"
NAME=node-check-vllm

[ -d "$MODEL_PATH" ] || { echo "MODEL_PATH does not exist: $MODEL_PATH"; exit 2; }
docker rm -f "$NAME" >/dev/null 2>&1 || true

docker run -d --name "$NAME" \
  --gpus "device=${GPU:-0}" --ipc host \
  -e HF_HUB_OFFLINE=1 -e TRANSFORMERS_OFFLINE=1 -e VLLM_NO_USAGE_STATS=1 -e DO_NOT_TRACK=1 \
  -v "$MODEL_PATH:/models/model:ro" \
  -p "127.0.0.1:${PORT:-8000}:8000" \
  "$IMAGE_VLLM" \
  --model /models/model \
  --served-model-name "$SERVED_NAME" \
  --host 0.0.0.0 --port 8000 \
  --tensor-parallel-size 1 \
  --max-model-len "$MAX_MODEL_LEN" \
  --gpu-memory-utilization "$GPU_UTIL" \
  --enable-prefix-caching \
  --tokenizer-mode mistral --config-format mistral --load-format mistral \
  --enable-auto-tool-choice --tool-call-parser mistral >/dev/null

echo "started $NAME; waiting for the model to load (up to 40 minutes)"
for i in $(seq 1 240); do
  if curl -sf "http://127.0.0.1:${PORT:-8000}/health" >/dev/null 2>&1; then
    echo "ready after about $((i * 10)) s"; exit 0
  fi
  if [ "$(docker inspect -f '{{.State.Running}}' "$NAME" 2>/dev/null)" != "true" ]; then
    echo "the server stopped; first error lines, then the last lines of its log:"
    docker logs "$NAME" 2>&1 | grep -m 8 -iE "error|exception|out of memory" || true
    docker logs --tail 30 "$NAME" 2>&1 || true
    exit 1
  fi
  sleep 10
done
echo "not ready after 40 minutes; see: docker logs $NAME"; exit 1
