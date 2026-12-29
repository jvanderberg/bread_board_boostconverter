#!/usr/bin/env bash
# Export the schematic as a PDF (with KiCad's part-property pop-ups) and as the PNG shown in the README.
#   tools/render_schematic.sh
# Needs kicad-cli (KiCad 10), pdftoppm (poppler) and ImageMagick.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SCH="$ROOT/kicad/boost_converter.kicad_sch"
CLI="${KICAD_CLI:-$(command -v kicad-cli || echo /Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli)}"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

rm -f "$ROOT/kicad/boost_converter.pdf" "$ROOT/schematic.png"
"$CLI" sch export pdf -o "$ROOT/kicad/boost_converter.pdf" "$SCH" >/dev/null
"$CLI" sch export pdf --exclude-drawing-sheet --no-background-color -o "$TMP/img.pdf" "$SCH" >/dev/null
pdftoppm -r 200 -png -singlefile "$TMP/img.pdf" "$TMP/img"
magick "$TMP/img.png" -trim +repage -bordercolor white -border 30 "$ROOT/schematic.png"

test -s "$ROOT/kicad/boost_converter.pdf" && test -s "$ROOT/schematic.png"
echo "wrote $ROOT/kicad/boost_converter.pdf"
echo "wrote $ROOT/schematic.png"
