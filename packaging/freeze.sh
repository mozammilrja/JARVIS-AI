#!/usr/bin/env bash
# Build in a dedicated environment so developer-only libraries never enter the sidecar.
source "$(dirname "$0")/../scripts/lib.sh"
cd "$ROOT"
work="$ROOT/build/packaging"
mkdir -p "$work"
builder="$VENV/packaging/bin/python"
[[ -x "$builder" ]] || python3 -m venv "$VENV/packaging"
"$builder" -m pip install --disable-pip-version-check -q pyinstaller==6.22.3 './apps/backend[voice]'
"$builder" -m PyInstaller --noconfirm --onedir --noupx --log-level WARN \
  --name jarvis-backend --distpath "$work/frozen" --workpath "$work/work" --specpath "$work" \
  --collect-data jarvis --add-binary "$("$builder" -c 'import sqlite_vec; print(sqlite_vec.loadable_path())').so:sqlite_vec" \
  --collect-data faster_whisper --collect-data openwakeword --collect-data piper_tts \
  --collect-binaries onnxruntime --copy-metadata ctranslate2 --copy-metadata faster-whisper \
  "$ROOT/packaging/sidecar.py"
"$work/frozen/jarvis-backend/jarvis-backend" --check
