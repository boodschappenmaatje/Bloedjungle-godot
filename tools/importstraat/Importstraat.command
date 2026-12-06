#!/usr/bin/env bash
# macOS: dubbelklik, of sleep een Meshy .zip/.glb op dit bestand. Draait de importstraat zonder AI.
cd "$(dirname "$0")/../.." || exit 1
python3 tools/importstraat/start.py "$@"
echo; read -r -p "Druk op Enter om te sluiten." _
