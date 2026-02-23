#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 1 ]]; then
  echo "Usage: $0 <name.html>"
  exit 1
fi

INPUT_HTML="$1"

if [[ ! -f "$INPUT_HTML" ]]; then
  echo "Error: input file not found: $INPUT_HTML"
  exit 1
fi

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
OUTPUT_DIR="$ROOT_DIR/output"

mkdir -p "$OUTPUT_DIR"

BASE_NAME="$(basename "$INPUT_HTML")"
STEM="${BASE_NAME%.*}"

CSV_FILE="$OUTPUT_DIR/${STEM}.csv"
DOT_FILE="$OUTPUT_DIR/${STEM}.dot"
SVG_FILE="$OUTPUT_DIR/${STEM}.svg"

python3 "$ROOT_DIR/html_table_to_csv.py" "$INPUT_HTML" "$CSV_FILE"
python3 "$ROOT_DIR/csv_to_dot.py" --html --color --events-only "$CSV_FILE" "$DOT_FILE"

dot -Tsvg "$DOT_FILE" -o "$SVG_FILE"

echo "Wrote: $DOT_FILE"
echo "Wrote: $SVG_FILE"
