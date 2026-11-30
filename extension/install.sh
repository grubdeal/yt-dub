#!/usr/bin/env bash
# Convenience installer for macOS/Linux. It does everything Chrome lets a
# script do (open the right page, put the folder path on your clipboard)
# and stops exactly where Chrome requires a human click: enabling
# Developer mode and choosing "Load unpacked" are deliberately not
# automated here — Chrome doesn't allow a script to do that silently, on
# purpose, and this tool respects that boundary.
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "yt-dub extension folder: $DIR"

copied=0
if command -v pbcopy >/dev/null 2>&1; then
  printf '%s' "$DIR" | pbcopy && copied=1
elif command -v xclip >/dev/null 2>&1; then
  printf '%s' "$DIR" | xclip -selection clipboard && copied=1
elif command -v xsel >/dev/null 2>&1; then
  printf '%s' "$DIR" | xsel --clipboard --input && copied=1
fi
if [ "$copied" = "1" ]; then
  echo "(path copied to clipboard)"
fi

open_chrome() {
  local url="chrome://extensions"
  if command -v open >/dev/null 2>&1; then
    open -a "Google Chrome" "$url" 2>/dev/null && return 0
    open "$url" 2>/dev/null && return 0
  fi
  for bin in google-chrome google-chrome-stable chromium chromium-browser; do
    if command -v "$bin" >/dev/null 2>&1; then
      "$bin" "$url" >/dev/null 2>&1 &
      return 0
    fi
  done
  if command -v xdg-open >/dev/null 2>&1; then
    xdg-open "$url" >/dev/null 2>&1 &
    return 0
  fi
  return 1
}

if ! open_chrome; then
  echo "Could not find Chrome/Chromium automatically — open it yourself."
fi

cat <<EOF

Next steps (Chrome requires these to be done by hand — no script can
click them for you, by design, for your own security):

  1. In the chrome://extensions tab that just opened, turn on
     "Developer mode" (top-right toggle).
  2. Click "Load unpacked".
  3. Paste this folder path (it's on your clipboard, if that worked):

     $DIR

Once loaded, open a YouTube tab and press Ctrl+Shift+Y
(Cmd+Shift+Y on macOS) to open the yt-dub popup.
EOF
