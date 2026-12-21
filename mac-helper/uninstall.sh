#!/bin/bash
# Stops the Canto Live helper and removes it from this Mac.
LABEL=com.cantolive.helper
launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null
rm -f "$HOME/Library/LaunchAgents/$LABEL.plist"
TS=/Applications/Tailscale.app/Contents/MacOS/Tailscale
[ -x "$TS" ] && "$TS" funnel --https=443 off 2>/dev/null
rm -rf "$HOME/CantoHelper"
echo "Canto Live helper removed."
