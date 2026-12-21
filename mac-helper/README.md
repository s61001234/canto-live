# Canto Live helper for a Mac

Runs Breeze-ASR-26 and Qwen3-ASR on an Apple-chip Mac so the app's "My Mac 台語" option can use them from anywhere.

Install (Terminal, one line):

    curl -fsSL https://raw.githubusercontent.com/s61001234/canto-live/main/mac-helper/install.sh | bash

- Needs about 16 GB free disk space. Downloads about 11 GB of models.
- Starts by itself after you log in, and keeps the Mac from idle sleep while it runs.
- Private web address comes from Tailscale Funnel (free account).
- Recordings are processed in memory and never saved.
- Remove: `~/CantoHelper/uninstall.sh`
