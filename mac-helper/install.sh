#!/bin/bash
# Installs the Canto Live helper on an Apple-chip Mac. Safe to run again: it keeps your passcode.
set -euo pipefail
DIR="$HOME/CantoHelper"; PORT=8765; LABEL=com.cantolive.helper
RAW="https://raw.githubusercontent.com/s61001234/canto-live/main/mac-helper"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
say(){ printf '\n\033[1m%s\033[0m\n' "$*"; }

[ "$(uname -s)" = Darwin ] && [ "$(uname -m)" = arm64 ] || { echo "This needs a Mac with an Apple chip."; exit 1; }
FREE=$(df -g "$HOME" | awk 'NR==2{print $4}')
[ "$FREE" -ge 16 ] || { echo "Needs about 16 GB free disk space; this Mac has ${FREE} GB."; exit 1; }
RAM=$(( $(sysctl -n hw.memsize) / 1073741824 ))
QWEN=Qwen/Qwen3-ASR-1.7B; [ "$RAM" -le 8 ] && QWEN=Qwen/Qwen3-ASR-0.6B
say "1/5  Getting the helper (memory: ${RAM} GB, Qwen model: ${QWEN#Qwen/})"
mkdir -p "$DIR/models"
curl -fsSL "$RAW/server.py" -o "$DIR/server.py"
curl -fsSL "$RAW/uninstall.sh" -o "$DIR/uninstall.sh"; chmod +x "$DIR/uninstall.sh"

say "2/5  Installing Python tools (a few minutes)"
export PATH="$HOME/.local/bin:$PATH"
command -v uv >/dev/null || curl -LsSf https://astral.sh/uv/install.sh | env UV_NO_MODIFY_PATH=1 sh
[ -x "$DIR/venv/bin/python" ] || uv venv -q --python 3.12 "$DIR/venv"
uv pip install -q --python "$DIR/venv/bin/python" torch numpy qwen-asr "huggingface_hub>=0.34"

say "3/5  Downloading Breeze and Qwen (about 11 GB, can take a while)"
"$DIR/venv/bin/python" - "$DIR/models" "$QWEN" <<'PY'
import sys
from huggingface_hub import snapshot_download
d, qwen = sys.argv[1], sys.argv[2]
for repo, name in (("MediaTek-Research/Breeze-ASR-26", "breeze"), (qwen, "qwen")):
    print("  downloading", repo, flush=True)
    snapshot_download(repo, local_dir=f"{d}/{name}", ignore_patterns=["training_args.bin", "*.md"])
PY

say "4/5  Starting the helper and keeping it running"
if [ ! -f "$DIR/config.json" ]; then
  PASS=$(LC_ALL=C tr -dc 'abcdefghjkmnpqrstuvwxyz23456789' </dev/urandom | head -c 10)
  printf '{"passcode": "%s", "port": %d, "origins": ["https://s61001234.github.io"]}\n' "$PASS" "$PORT" > "$DIR/config.json"
fi
chmod 600 "$DIR/config.json"
mkdir -p "$HOME/Library/LaunchAgents"
cat > "$PLIST" <<PL
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>$LABEL</string>
  <key>ProgramArguments</key><array>
    <string>/usr/bin/caffeinate</string><string>-i</string>
    <string>$DIR/venv/bin/python</string><string>$DIR/server.py</string>
  </array>
  <key>EnvironmentVariables</key><dict>
    <key>HF_HUB_OFFLINE</key><string>1</string>
    <key>PYTORCH_ENABLE_MPS_FALLBACK</key><string>1</string>
  </dict>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><true/>
  <key>StandardOutPath</key><string>$DIR/helper.log</string>
  <key>StandardErrorPath</key><string>$DIR/helper.log</string>
</dict></plist>
PL
launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true
launchctl bootstrap "gui/$(id -u)" "$PLIST"
for _ in $(seq 30); do curl -fs "http://127.0.0.1:$PORT/health" >/dev/null && break; sleep 1; done
curl -fs "http://127.0.0.1:$PORT/health" >/dev/null || { echo "The helper did not start. See $DIR/helper.log"; exit 1; }

say "5/5  Private web address"
TS=/Applications/Tailscale.app/Contents/MacOS/Tailscale
ADDR=""
if [ -x "$TS" ] && "$TS" status >/dev/null 2>&1; then
  "$TS" funnel --bg "$PORT" || true
  ADDR=$("$TS" status --json | "$DIR/venv/bin/python" -c 'import sys,json;print("https://"+json.load(sys.stdin)["Self"]["DNSName"].rstrip("."))' 2>/dev/null || true)
fi
echo
echo "============================================"
if [ -n "$ADDR" ]; then echo "  Mac address:  $ADDR"; else echo "  Mac address:  not set yet (Tailscale needed)"; fi
echo "  Passcode:     $(sed -E 's/.*"passcode": "([^"]+)".*/\1/' "$DIR/config.json")"
echo "============================================"
echo "The models finish loading in the background over the next few minutes."
