#!/usr/bin/env bash
# Start the model server for the node check. Edit the three settings, then: bash serve.sh
set -euo pipefail

# ---- settings -----------------------------------------------------------------------------
IMAGE="vllm/vllm-openai:v0.32.0"     # or the same image under your internal registry's name
MODEL_PATH="/data/models/Devstral-Small-2-24B-Instruct-2512"   # folder holding the model files
GPU="0"                              # which GPU to use (index from nvidia-smi)
# ---- tested values: change only if the card is smaller than 96 GB ---------------------------
MAX_MODEL_LEN=131072
GPU_UTIL=0.90
PORT=8000
NAME=node-check-vllm
# -------------------------------------------------------------------------------------------

[ -d "$MODEL_PATH" ] || { echo "MODEL_PATH does not exist: $MODEL_PATH"; exit 2; }
docker rm -f "$NAME" >/dev/null 2>&1 || true

docker run -d --name "$NAME" \
  --gpus "device=$GPU" --ipc host \
  -e HF_HUB_OFFLINE=1 -e TRANSFORMERS_OFFLINE=1 -e VLLM_NO_USAGE_STATS=1 -e DO_NOT_TRACK=1 \
  -v "$MODEL_PATH:/models/devstral:ro" \
  -p "127.0.0.1:$PORT:8000" \
  "$IMAGE" \
  --model /models/devstral \
  --served-model-name devstral-small-2 \
  --host 0.0.0.0 --port 8000 \
  --tensor-parallel-size 1 \
  --max-model-len "$MAX_MODEL_LEN" \
  --gpu-memory-utilization "$GPU_UTIL" \
  --enable-prefix-caching \
  --tokenizer-mode mistral --config-format mistral --load-format mistral \
  --enable-auto-tool-choice --tool-call-parser mistral >/dev/null

echo "started $NAME; waiting for the model to load (up to 40 minutes)"
for i in $(seq 1 240); do
  if curl -sf "http://127.0.0.1:$PORT/health" >/dev/null 2>&1; then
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
