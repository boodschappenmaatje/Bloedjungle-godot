#!/bin/bash
# Zet Godot klaar in cloudsessies zodat tools/run_tests.sh daar kan draaien.
# Versie volgt .github/workflows/ios.yml (VERSION=...).
set -euo pipefail
[ "${CLAUDE_CODE_REMOTE:-}" = "true" ] || exit 0
cd "${CLAUDE_PROJECT_DIR:-.}"

VERSION="$(grep -m1 -oE 'VERSION=[0-9]+\.[0-9]+(\.[0-9]+)?' .github/workflows/ios.yml | cut -d= -f2)"
VERSION="${VERSION:-4.7.2}"
DIR=/opt/godot-$VERSION
BIN=$DIR/godot

if [ ! -x "$BIN" ]; then
  tmp="$(mktemp -d)"
  curl --fail --location --retry 4 --retry-all-errors --connect-timeout 30 --max-time 600 \
    "https://github.com/godotengine/godot/releases/download/${VERSION}-stable/Godot_v${VERSION}-stable_linux.x86_64.zip" \
    --output "$tmp/godot.zip"
  unzip -q "$tmp/godot.zip" -d "$tmp"
  mkdir -p "$DIR"
  mv "$tmp"/Godot_v*linux.x86_64 "$BIN"
  chmod +x "$BIN"
  rm -rf "$tmp"
fi
ln -sf "$BIN" /usr/local/bin/godot

# Eerste keer: assets importeren (ca. 4 min); daarna overgeslagen dankzij .godot/ (staat in .gitignore)
if [ ! -d .godot/imported ]; then
  timeout 900 godot --headless --path . --import >/dev/null 2>&1 || true
fi

# Elke sessie: pad voor tools/run_tests.sh
if [ -n "${CLAUDE_ENV_FILE:-}" ]; then
  echo "export GODOT=$BIN" >> "$CLAUDE_ENV_FILE"
fi
