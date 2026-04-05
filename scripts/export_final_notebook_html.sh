#!/usr/bin/env bash
# Export the final-report notebook to HTML.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
python3 -m jupyter nbconvert \
  --to html \
  --output-dir reports \
  --output final_report_HR_RAG.html \
  notebooks/final_report_HR_RAG.ipynb
echo "Wrote $ROOT/reports/final_report_HR_RAG.html"
