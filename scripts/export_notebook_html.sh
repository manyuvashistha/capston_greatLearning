#!/usr/bin/env bash
# Export the interim notebook to HTML (open in browser and Print > Save as PDF if needed).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
NB="notebooks/interim_report_HR_RAG.ipynb"
OUT_DIR="reports"
OUT_NAME="interim_report_HR_RAG.html"

if [[ ! -f "$NB" ]]; then
  echo "Missing: $NB" >&2
  exit 1
fi

python3 -m jupyter nbconvert \
  --to html \
  --output-dir "$OUT_DIR" \
  --output "$OUT_NAME" \
  "$NB"

echo "Wrote $ROOT/$OUT_DIR/$OUT_NAME"
