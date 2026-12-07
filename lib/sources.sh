# Load sources.env. Sourced by the scripts; not run directly.
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SOURCES_FILE="${SOURCES_FILE:-$REPO_ROOT/sources.env}"
if [ ! -f "$SOURCES_FILE" ]; then
  echo "No sources file at $SOURCES_FILE"
  echo "Copy sources.env.example to sources.env and fill it in."
  exit 2
fi
set -a
# shellcheck disable=SC1090
. "$SOURCES_FILE"
set +a
[ -n "${HTTPS_PROXY:-}" ] || unset HTTPS_PROXY
[ -n "${CA_BUNDLE:-}" ] || unset CA_BUNDLE
for v in IMAGE_VLLM MODEL_PATH ENDPOINT_URL SERVED_NAME; do
  [ -n "${!v:-}" ] || { echo "$v is not set in $SOURCES_FILE"; exit 2; }
done
