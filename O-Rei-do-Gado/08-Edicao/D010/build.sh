#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export BOOK_SHA="$1" BOOK_EDITION="${2:-R8}"
case "$BOOK_EDITION" in
  R8) export BOOK_DATE=2026-12-07 ;;
  D011) export BOOK_DATE="${3:?informe YYYY-MM-DD para D011}" ;;
  *) printf '%s\n' 'edição desconhecida' >&2; exit 2 ;;
esac
python -c 'from datetime import date; import sys; d=sys.argv[1]; sys.exit(0 if date.fromisoformat(d).isoformat()==d else 2)' "$BOOK_DATE"
python monta.py
pandoc -f markdown+pipe_tables+header_attributes -t html5 -s miolo.md -M title="O Rei do Gado" -o livro.html
python pdf.py
pdftoppm -f 1 -l 1 -r 105 -singlefile -png O-Rei-do-Gado-volume-unico.pdf capa
pandoc -f markdown+pipe_tables+header_attributes -t epub3 --toc --toc-depth=2 --split-level=1 --css=epub.css --epub-cover-image=capa.png -M title="O Rei do Gado" -M lang=pt-BR -M date="$BOOK_DATE" -o livro-bruto.epub miolo.md
python epub-reflow.py livro-bruto.epub O-Rei-do-Gado-volume-unico.epub
python qa-reflow.py livro-bruto.epub O-Rei-do-Gado-volume-unico.epub
