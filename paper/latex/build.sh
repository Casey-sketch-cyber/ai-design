#!/usr/bin/env bash
# Build the PLOS manuscript, its standalone TeX file and an illustrated author copy.
set -euo pipefail

src="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
parent="${LATEX_BUILD_ROOT:-$src}"
mkdir -p "$parent"
parent="$(cd "$parent" && pwd)"
work="$(mktemp -d "$parent/.plos-build.XXXXXXXX")"
printf 'Compiling in %s\n' "$work"

if [[ -n "${FIGURE_SOURCE_DIR:-}" ]]; then
    figure_source="$(cd "$FIGURE_SOURCE_DIR" && pwd)"
fi

python="${PYTHON:-python3}"
pdftex="${PDFLATEX:-pdflatex}"
bibtex="${BIBTEX:-bibtex}"
export SOURCE_DATE_EPOCH="${SOURCE_DATE_EPOCH:-$(git -C "$src" log -1 --format=%ct -- main.tex references.bib plos2025.bst 2>/dev/null || true)}"
export SOURCE_DATE_EPOCH="${SOURCE_DATE_EPOCH:-946684800}"
export FORCE_SOURCE_DATE=1

compile_pdf() {
    if ! "$pdftex" -interaction=nonstopmode -halt-on-error -file-line-error "$1.tex" > "$1.stdout"; then
        tail -n 35 "$1.stdout" >&2
        return 1
    fi
}

finish_pdf() {
    # lineno, lastpage and named supporting-information references can need a third pass.
    for pass in 1 2 3 4; do
        compile_pdf "$1"
        if [[ "$pass" != 1 ]] && ! grep -Eq 'Rerun to get cross-references right|Rerun to get outlines right|Label\(s\) may have changed' "$1.log"; then
            if grep -Eq 'There were undefined (references|citations)|Citation .* undefined|Reference .* undefined|Overfull \\[hv]box|Missing character:' "$1.log"; then
                printf 'Unresolved references, missing characters or overflow in %s.log\n' "$1" >&2
                return 1
            fi
            return 0
        fi
    done
    printf 'Cross-references have not stabilized in %s.log\n' "$1" >&2
    return 1
}

cd "$work"
cp "$src/plos2025.bst" .
cp "$src/main.tex" .
"$python" "$src/prepare_sources.py" bib
compile_pdf main
"$bibtex" main
"$python" "$src/prepare_sources.py" tex
# Compile the exact single-file manuscript supplied to production.
cp main-submission.tex main.tex
finish_pdf main

figure_args=()
if [[ -n "${figure_source:-}" ]]; then
    figure_args+=(--source "$figure_source")
fi
"$python" "$src/prepare_figures.py" "$work" "${figure_args[@]}"
finish_pdf main-reading

# Install outputs only when both versions have compiled successfully.
cp main-submission.tex main.pdf main-reading.pdf "$src/"
printf 'Built %s, %s and %s\n' "$src/main-submission.tex" "$src/main.pdf" "$src/main-reading.pdf"
if [[ "${KEEP_LATEX_BUILD:-0}" != "1" ]]; then
    cd "$src"
    rm -r -- "$work"
fi
