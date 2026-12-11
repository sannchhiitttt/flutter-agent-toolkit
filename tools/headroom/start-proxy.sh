#!/usr/bin/env bash
# Launch Headroom local compression proxy on Linux / macOS
set -euo pipefail

PORT="${1:-${HEADROOM_PORT:-8787}}"

resolve_headroom() {
  if command -v headroom &>/dev/null; then
    command -v headroom
    return 0
  fi
  for candidate in \
    "$HOME/.local/bin/headroom" \
    "$HOME/.cargo/bin/headroom" \
    "/opt/homebrew/bin/headroom" \
    "/usr/local/bin/headroom"; do
    if [ -x "$candidate" ]; then
      echo "$candidate"
      return 0
    fi
  done
  return 1
}

HEADROOM_BIN="$(resolve_headroom || true)"
if [ -z "$HEADROOM_BIN" ]; then
  echo "[ERROR] 'headroom' executable not found. Install it with: uv tool install \"headroom-ai[all]\"" >&2
  exit 1
fi

echo "Starting Headroom proxy on http://127.0.0.1:${PORT}"
echo "Configure your agent/client with:"
echo "  export ANTHROPIC_BASE_URL=http://127.0.0.1:${PORT}"
echo "  export OPENAI_BASE_URL=http://127.0.0.1:${PORT}/v1"
echo "Or launch Claude Code wrapped directly via: $HEADROOM_BIN wrap claude"
echo ""

exec "$HEADROOM_BIN" proxy --port "$PORT"
