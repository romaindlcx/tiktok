#!/usr/bin/env bash
# Rend toutes les vidéos en file d'attente : bash pipeline/run.sh
cd "$(dirname "$0")/.." && pip install -q edge-tts pillow 2>/dev/null
for f in scripts/queue/*.json; do [ -e "$f" ] && python3 pipeline/formats.py "$f"; done
