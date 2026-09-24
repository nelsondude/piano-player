#!/bin/zsh
# Build a portable, ad-hoc-signed archive.  The recipient only needs to unzip
# it and drag Piano Player.app to Applications; their VST3 and license remain local.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
ARCHIVE_DIR="$ROOT/dist"
STAGE_DIR="$(mktemp -d)"
trap 'rm -rf "$STAGE_DIR"' EXIT
APP="$STAGE_DIR/Piano Player.app"

PIANO_APP="$APP" "$ROOT/player" --build-only
mkdir -p "$ARCHIVE_DIR"
rm -f "$ARCHIVE_DIR/Piano-Player-macos.zip"
ditto -c -k --sequesterRsrc --keepParent "$APP" "$ARCHIVE_DIR/Piano-Player-macos.zip"
CHECK_DIR="$STAGE_DIR/extracted"
ditto -x -k "$ARCHIVE_DIR/Piano-Player-macos.zip" "$CHECK_DIR"
uv run python "$ROOT/scripts/verify_macos_bundle.py" "$CHECK_DIR/Piano Player.app"
echo "$ARCHIVE_DIR/Piano-Player-macos.zip"
