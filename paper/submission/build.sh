#!/usr/bin/env bash
# Build only the cover letter. The manuscript is built by paper/latex/build.sh.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

PANDOC_BIN="${PANDOC:-pandoc}"
if ! command -v "${PANDOC_BIN}" >/dev/null 2>&1; then
  echo "Error: pandoc not found in PATH. Install pandoc >= 2.11 or set PANDOC=/path/to/pandoc." >&2
  exit 1
fi

"${PANDOC_BIN}" "${SCRIPT_DIR}/cover-letter.md" \
  --from=markdown+hard_line_breaks \
  --reference-doc="${SCRIPT_DIR}/cover-letter-reference.docx" \
  --to=docx \
  --output="${SCRIPT_DIR}/cover-letter.docx"

echo "Built cover-letter.docx using $("${PANDOC_BIN}" --version | head -n 1)"
