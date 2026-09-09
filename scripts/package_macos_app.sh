#!/bin/zsh
# Build a portable, ad-hoc-signed archive.  The recipient only needs to unzip
# it and drag Piano Player.app to Applications; their VST3 and license remain local.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
ARCHIVE_DIR="$ROOT/dist"
APP="/Applications/Piano Player.app"

"$ROOT/player" --build-only
mkdir -p "$ARCHIVE_DIR"
rm -f "$ARCHIVE_DIR/Piano-Player-macos.zip"
ditto -c -k --sequesterRsrc --keepParent "$APP" "$ARCHIVE_DIR/Piano-Player-macos.zip"
echo "$ARCHIVE_DIR/Piano-Player-macos.zip"
