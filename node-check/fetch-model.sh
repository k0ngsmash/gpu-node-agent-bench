#!/usr/bin/env bash
# Optional: fetch the model into MODEL_PATH from HF_ENDPOINT (the public site or a mirror).
# Uses the Python library inside the model server image, so nothing is installed on the host.
# Skip this script if models reach the machine another way; only MODEL_PATH matters afterwards.
#   bash node-check/fetch-model.sh
set -euo pipefail
. "$(dirname "$0")/../lib/sources.sh"
[ -n "${HF_ENDPOINT:-}" ] || { echo "HF_ENDPOINT is empty: place the model at $MODEL_PATH yourself"; exit 2; }
mkdir -p "$MODEL_PATH"

ARGS=(--rm --network host -v "$MODEL_PATH:/dest" -e HF_ENDPOINT="$HF_ENDPOINT"
      -e MODEL_ID="$MODEL_ID" -e MODEL_REVISION="${MODEL_REVISION:-main}")
[ -n "${HTTPS_PROXY:-}" ] && ARGS+=(-e HTTPS_PROXY="$HTTPS_PROXY" -e NO_PROXY="${NO_PROXY:-}")
if [ -n "${CA_BUNDLE:-}" ]; then
  ARGS+=(-v "$CA_BUNDLE:/ca.pem:ro" -e REQUESTS_CA_BUNDLE=/ca.pem -e SSL_CERT_FILE=/ca.pem)
fi

docker run "${ARGS[@]}" --entrypoint python3 "$IMAGE_VLLM" -c '
import os
from huggingface_hub import snapshot_download
snapshot_download(
    os.environ["MODEL_ID"], revision=os.environ["MODEL_REVISION"], local_dir="/dest",
    allow_patterns=["consolidated-*.safetensors", "consolidated.safetensors.index.json",
                    "params.json", "tekken.json", "*.jinja", "*SYSTEM_PROMPT.txt", "LICENSE*"])
print("model files are in /dest")
'
ls -la "$MODEL_PATH" | head -20
