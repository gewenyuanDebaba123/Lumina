#!/usr/bin/env bash
set -euo pipefail

# Lumina (BuBei Studio Theme for Anki Desktop macOS) — One-Click Installer
# Usage:
#   ./install.sh                  # Install/upgrade add-on + HD natural voice engine (edge-tts)
#   ./install.sh --icon           # Also apply custom Lumina Rainbow Magnifying Glass icon
#   ./install.sh --rename-app     # Also rename /Applications/Anki.app -> /Applications/Lumina.app + apply icon

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRC_ADDON="$SCRIPT_DIR/bubei_theme"
ANKI_ADDONS_DIR="$HOME/Library/Application Support/Anki2/addons21"
DST_ADDON="$ANKI_ADDONS_DIR/bubei_theme"
ICON_PNG="$SCRIPT_DIR/assets/Lumina.png"

APPLY_ICON=0
RENAME_APP=0
for arg in "$@"; do
  case "$arg" in
    --icon) APPLY_ICON=1 ;;
    --rename-app) RENAME_APP=1; APPLY_ICON=1 ;;
    *) ;;
  esac
done

echo "==> Installing Lumina (BuBei Studio Theme for Anki)..."

if [[ ! -d "$SRC_ADDON" ]]; then
  echo "Error: bubei_theme folder not found at $SRC_ADDON" >&2
  exit 1
fi

# 1. Check Anki Desktop installation
APP_PATH=""
if [[ -d "/Applications/Lumina.app" ]]; then
  APP_PATH="/Applications/Lumina.app"
elif [[ -d "/Applications/Anki.app" ]]; then
  APP_PATH="/Applications/Anki.app"
else
  echo "Warning: Neither /Applications/Anki.app nor /Applications/Lumina.app was found."
  echo "Please install Anki Desktop first: brew install --cask anki  (or https://apps.ankiweb.net)"
fi

# 2. Copy add-on cleanly while preserving any existing personal user_state / audio_cache / dict_cache
mkdir -p "$ANKI_ADDONS_DIR"
mkdir -p "$DST_ADDON"

rsync -a --delete \
  --exclude='user_state.json' \
  --exclude='audio_cache/' \
  --exclude='.venv/' \
  --exclude='data/dict_cache.json' \
  --exclude='__pycache__/' \
  --exclude='.DS_Store' \
  "$SRC_ADDON/" "$DST_ADDON/"

echo "  [1/3] Add-on files synced to: $DST_ADDON"

# 3. Create isolated .venv and install edge-tts for Copilot V2 HD natural example voices
if command -v python3 >/dev/null 2>&1; then
  if [[ ! -x "$DST_ADDON/.venv/bin/edge-tts" ]]; then
    echo "  [2/3] Setting up isolated HD neural voice engine (edge-tts)..."
    python3 -m venv "$DST_ADDON/.venv"
    "$DST_ADDON/.venv/bin/pip" install -q --upgrade pip >/dev/null 2>&1 || true
    "$DST_ADDON/.venv/bin/pip" install -q --upgrade edge-tts
  else
    echo "  [2/3] HD neural voice engine already installed."
  fi
else
  echo "  [2/3] Skipping edge-tts setup (python3 not found; word pronunciation still works via Youdao)."
fi

# 4. Optional: Rename Anki.app -> Lumina.app & apply custom icon (Gatekeeper-safe via NSWorkspace!)
if [[ "$RENAME_APP" -eq 1 && -d "/Applications/Anki.app" && ! -d "/Applications/Lumina.app" ]]; then
  echo "  [3/3] Renaming /Applications/Anki.app -> /Applications/Lumina.app..."
  mv "/Applications/Anki.app" "/Applications/Lumina.app"
  APP_PATH="/Applications/Lumina.app"
fi

if [[ "$APPLY_ICON" -eq 1 && -n "$APP_PATH" && -f "$ICON_PNG" ]]; then
  echo "  [3/3] Applying Lumina custom app icon to $APP_PATH (Gatekeeper-safe)..."
  LUMINA_ICON_PNG="$ICON_PNG" LUMINA_APP_PATH="$APP_PATH" osascript -l JavaScript -e '
    ObjC.import("AppKit");
    var env = $.NSProcessInfo.processInfo.environment;
    var iconPath = env.objectForKey("LUMINA_ICON_PNG");
    var appPath = env.objectForKey("LUMINA_APP_PATH");
    var img = $.NSImage.alloc.initWithContentsOfFile(iconPath);
    if (img) $.NSWorkspace.sharedWorkspace.setIconForFileOptions(img, appPath, 0);
  ' >/dev/null 2>&1 || true
else
  echo "  [3/3] Skipped app icon/rename (pass --icon or --rename-app to enable)."
fi

echo ""
echo "Lumina installed successfully!"
echo "Please quit (Cmd+Q) and reopen ${APP_PATH:-Anki} to enjoy Lumina."
