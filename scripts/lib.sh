# Shared helpers for JARVIS scripts. Source, don't execute.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VENV="$ROOT/.venv"
PY="$VENV/bin/python"
DEV_DIR="$ROOT/.jarvis/dev"
OLLAMA_BIN="$(command -v ollama 2>/dev/null || echo "$HOME/.local/opt/ollama/bin/ollama")"
info() { printf '\033[36m[jarvis]\033[0m %s\n' "$*"; }
warn() { printf '\033[33m[jarvis]\033[0m %s\n' "$*" >&2; }
die()  { printf '\033[31m[jarvis]\033[0m %s\n' "$*" >&2; exit 1; }
need_venv() { [[ -x "$PY" ]] || die "Python venv missing. Run: bash scripts/setup-dev.sh"; }
ollama_up() { curl -fsS -m 2 http://127.0.0.1:11434/api/version >/dev/null 2>&1; }
