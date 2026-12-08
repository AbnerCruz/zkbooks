#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
BOOK_SHA="$1" python monta.py
pandoc -f markdown+pipe_tables+header_attributes -t html5 -s miolo.md -M title="O Rei do Gado" -o livro.html
python pdf.py
pdftoppm -f 1 -l 1 -r 105 -singlefile -png O-Rei-do-Gado-volume-unico.pdf capa
pandoc -f markdown+pipe_tables+header_attributes -t epub3 --toc --toc-depth=2 --split-level=1 --css=epub.css --epub-cover-image=capa.png -M title="O Rei do Gado" -M lang=pt-BR -M date=2026-12-07 -o livro-bruto.epub miolo.md
python epub-reflow.py livro-bruto.epub O-Rei-do-Gado-volume-unico.epub
python qa-reflow.py livro-bruto.epub O-Rei-do-Gado-volume-unico.epub
