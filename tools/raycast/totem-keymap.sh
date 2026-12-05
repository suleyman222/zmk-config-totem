#!/bin/bash

# Raycast Script Command: shows the TOTEM keymap cheat sheet in a small window.
# Add this folder in Raycast (Settings → Extensions → + → Add Script Directory),
# then give "TOTEM Keymap" a hotkey. Esc closes the window.
#
# @raycast.schemaVersion 1
# @raycast.title TOTEM Keymap
# @raycast.mode silent
# @raycast.icon ⌨️
# @raycast.packageName TOTEM
# @raycast.description Show the TOTEM keymap cheat sheet

REPO="$(cd "$(dirname "$0")/../.." && pwd)"
/usr/bin/env python3 "$REPO/tools/keymap_viewer.py" >/dev/null || exit 1

# Separate Chrome profile = its own small app window, no tabs/toolbar,
# and Chrome remembers where you put it and how big it is.
open -na "Google Chrome" --args \
  --user-data-dir="$HOME/Library/Application Support/totem-keymap-chrome" \
  --app="file://$REPO/keymap.html" \
  --window-size=1280,660 \
  --no-first-run --no-default-browser-check
