#!/usr/bin/env bash
# install.sh — one-shot deploy of the screenshot-renamer + file-tidy daemon.
# Idempotent. Safe to re-run. macOS (launchd) and Linux (best-effort).
#
#   git clone https://github.com/t1c1/screenshot-renamer.git
#   cd screenshot-renamer && ./install.sh
#
# Flags:
#   --no-ai        skip the Ollama llava model pull (app-name naming only)
#   --dest DIR     screenshot destination (default ~/Pictures/Screenshots)
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PY="$(command -v python3)"
DEST="$HOME/Pictures/Screenshots"
WANT_AI=1

while [ $# -gt 0 ]; do
  case "$1" in
    --no-ai) WANT_AI=0 ;;
    --dest)  DEST="$2"; shift ;;
    *) echo "unknown flag: $1"; exit 1 ;;
  esac
  shift
done

echo "== screenshot-renamer install =="
echo "   repo:   $HERE"
echo "   python: $PY"
echo "   dest:   $DEST"

# 1. Python deps
echo "== [1/4] installing Python deps =="
"$PY" -m pip install --quiet --upgrade -r "$HERE/requirements.txt"

# 2. AI vision model (local, free) — only if Ollama is present and AI wanted
if [ "$WANT_AI" -eq 1 ]; then
  if command -v ollama >/dev/null 2>&1; then
    echo "== [2/4] pulling llava vision model (local AI) =="
    ollama pull llava || echo "   (llava pull failed — daemon will fall back to app-name naming)"
  else
    echo "== [2/4] Ollama not found — skipping AI model (app-name naming only) =="
    echo "   install Ollama from https://ollama.com to enable content-aware naming"
    WANT_AI=0
  fi
else
  echo "== [2/4] --no-ai: skipping vision model =="
fi

# 3. Config (only write if absent — never clobber an existing setup)
echo "== [3/4] writing config (~/.screenshot-renamer/) =="
CFG="$HOME/.screenshot-renamer"
mkdir -p "$CFG" "$DEST"
if [ ! -f "$CFG/config.json" ]; then
  cat > "$CFG/config.json" <<JSON
{
  "destination": "$DEST",
  "watch_dirs": ["$HOME/Desktop", "$HOME/Downloads"],
  "auto_open": false,
  "tidy_files": true,
  "organize_by_date": true,
  "organize_by_app": false
}
JSON
  echo "   wrote config.json"
else
  echo "   config.json exists — left untouched"
fi
AI_FLAG=$([ "$WANT_AI" -eq 1 ] && echo true || echo false)
if [ ! -f "$CFG/api_config.json" ]; then
  cat > "$CFG/api_config.json" <<JSON
{
  "provider": "ollama",
  "ollama_model": "llava",
  "ai_enabled": $AI_FLAG,
  "ai_fallback": true
}
JSON
  echo "   wrote api_config.json"
else
  echo "   api_config.json exists — left untouched"
fi

# 4. Install background service (launchd on macOS, Task Scheduler on Windows)
echo "== [4/4] installing background service =="
"$PY" "$HERE/screenshot_watcher.py" --install

echo ""
echo "== done =="
echo "   logs:   ~/.screenshot-renamer/{output,error}.log"
echo "   moves:  ~/.config/desktop-tidy/moves.log"
echo "   status: launchctl list com.tomciszek.screenshot-renamer"
echo "   stop:   $PY $HERE/screenshot_watcher.py --uninstall"
