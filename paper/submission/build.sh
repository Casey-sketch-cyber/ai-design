#!/usr/bin/env bash
# Reproducible PLOS ONE Word (.docx) build script.
# Builds paper/submission/manuscript.docx from paper/manuscript.md and
# paper/references.bib using the locally adapted CSL Project PLOS style (Vancouver numbered
# square-bracket citations) and project reference.docx template (single-column,
# double-spaced Times New Roman 12 pt, continuous line numbers, page numbers,
# <= 3 heading levels, black editable tables).
#
# Usage (from repository root or paper/submission/):
#   bash paper/submission/build.sh
#
# Requirements:
#   - pandoc >= 2.11 (tested with pandoc 3.8.3; includes built-in --citeproc)
#
# CSL source:
#   https://raw.githubusercontent.com/citation-style-language/styles/master/plos.csl

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PAPER_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"

PANDOC_BIN="${PANDOC:-pandoc}"
if ! command -v "${PANDOC_BIN}" >/dev/null 2>&1; then
  echo "Error: pandoc not found in PATH. Install pandoc >= 2.11 or set PANDOC=/path/to/pandoc." >&2
  exit 1
fi

INPUT_MD="${PAPER_DIR}/manuscript.md"
BIB_FILE="${PAPER_DIR}/references.bib"
CSL_FILE="${SCRIPT_DIR}/plos.csl"
REF_DOCX="${SCRIPT_DIR}/reference.docx"
LUA_FILTER="${SCRIPT_DIR}/plos_filter.lua"
OUTPUT_DOCX="${SCRIPT_DIR}/manuscript.docx"

"${PANDOC_BIN}" "${INPUT_MD}" \
  --from=markdown+tex_math_dollars+pipe_tables+strikeout+superscript+subscript \
  --to=docx \
  --citeproc \
  --bibliography="${BIB_FILE}" \
  --csl="${CSL_FILE}" \
  --lua-filter="${LUA_FILTER}" \
  --reference-doc="${REF_DOCX}" \
  --output="${OUTPUT_DOCX}"

"${PANDOC_BIN}" "${SCRIPT_DIR}/cover-letter.md" \
  --from=markdown+hard_line_breaks \
  --reference-doc="${SCRIPT_DIR}/cover-letter-reference.docx" \
  --to=docx \
  --output="${SCRIPT_DIR}/cover-letter.docx"

echo "Built manuscript.docx and cover-letter.docx using $("${PANDOC_BIN}" --version | head -n 1)"
