#!/usr/bin/env bash
# Detect hardware and toolchain; exit non-zero only if a hard requirement is missing.
source "$(dirname "$0")/lib.sh"
missing=0
row() { printf '  %-22s %s\n' "$1" "$2"; }
check() { local name=$1 cmd=$2 req=${3:-optional}
  if command -v "$cmd" >/dev/null 2>&1; then row "$name" "$("$cmd" --version 2>&1 | head -1)";
  else row "$name" "MISSING ($req)"; [[ $req == required ]] && missing=1; fi; }
echo "== Platform"
row OS "$(. /etc/os-release && echo "$PRETTY_NAME")"; row Kernel "$(uname -r)"; row Arch "$(uname -m)"
row "CPU threads" "$(nproc)"; row RAM "$(free -h | awk '/Mem:/{print $2" total, "$7" available"}')"
row Swap "$(free -h | awk '/Swap:/{print $2" total, "$3" used"}')"
row Session "${XDG_SESSION_TYPE:-unknown} / ${XDG_CURRENT_DESKTOP:-unknown}"
row GPU "$(lspci 2>/dev/null | grep -iE 'vga|3d' | sed 's/.*: //' | paste -sd'; ' -)"
row "GPU kernel driver" "$(lsmod | grep -oE '^(nvidia|nouveau|amdgpu|i915)' | sort -u | paste -sd, -)"
echo "== Toolchain"
check Node node required; check npm npm required; check Python python3 required
check Rust rustc "required for desktop build"; check Cargo cargo "required for desktop build"
check FFmpeg ffmpeg "required for voice"; check Docker docker; check Git git
if [[ -x "$OLLAMA_BIN" ]]; then row Ollama "$("$OLLAMA_BIN" --version 2>&1 | tail -1) ($(ollama_up && echo running || echo stopped))"; else row Ollama "MISSING (required for local AI)"; fi
echo "== Tauri system libraries"
for pc in webkit2gtk-4.1 javascriptcoregtk-4.1 libsoup-3.0 ayatana-appindicator3-0.1 librsvg-2.0; do
  if pkg-config --exists "$pc" 2>/dev/null; then row "$pc" ok; else row "$pc" "MISSING (apt: see docs/13-deployment/LOCAL-DEVELOPMENT.md)"; fi
done
echo "== Desktop integration"
for t in gtk-launch notify-send wpctl busctl gdbus systemctl; do row "$t" "$(command -v $t >/dev/null && echo ok || echo missing)"; done
exit $missing
