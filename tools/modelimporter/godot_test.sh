#!/usr/bin/env bash
# Godot-importtest van een importer-uitvoer: laadt het .glb, controleert de animaties en dat botten/wielen echt bewegen.
#   tools/modelimporter/godot_test.sh <speler.glb> <jeep.glb>      (godot 4.7.x moet op het pad staan)
# De test werkt in een tijdelijk leeg Godot-project (snel, geen volledige import van het spel).
set -euo pipefail
T="$(mktemp -d)"; HERE="$(cd "$(dirname "$0")" && pwd)"
cp "$1" "$T/speler.glb"; cp "$2" "$T/jeep.glb"; cp "$HERE/godot_test.gd" "$T/test.gd"
printf 'config_version=5\n[application]\nconfig/name="importer-test"\n' > "$T/project.godot"
timeout 600 godot --headless --path "$T" --import >/dev/null 2>&1 || true
timeout 120 godot --headless --path "$T" -s test.gd 2>&1 | tee "$T/uit.log" | grep -E "animaties|draait|loop|GODOT-TEST|FAIL|ERROR" || true
grep -q "GODOT-TEST PASS" "$T/uit.log"
