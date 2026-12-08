# E7 — Produção e prova de leitura de O Rei do Gado

Esta pasta é de produção; nenhum relatório é usado no miolo. Original congelado: `9daaaeb68c1b5b8805a09574d14dcf49b86a094e`, em `O-Rei-do-Gado/07-Manuscrito/D012/`. Use apenas os seis arquivos autorizados, na ordem abaixo.

```sh
./build.sh final 2026-12-08 9daaaeb68c1b5b8805a09574d14dcf49b86a094e \
  input/NARRATIVA.md input/CONSULTA-ACESSO.md input/CONSULTA-ANIMAIS.md \
  input/CONSULTA-OPERACAO.md input/CONSULTA-EXERCICIOS.md input/REFERENCIAS.md
python check.py final
python reader_qa.py final --reader /seu/foliate-js --chromium /seu/chromium
```

Dependências usadas: Pandoc 3.1.11.1, ReportLab 4.4.9, lxml 6.1.1, PyMuPDF 1.26.6, pypdf 6.21.4, Poppler `pdftoppm`; fontes Noto Serif, Noto Serif Display, Noto Sans e DejaVu Sans. Teste de leitura: Playwright, revisão `78914ae` de Foliate JS, Chromium 158.0.8127.0, conteúdo servido localmente com tráfego externo bloqueado. Kit de execução: build.sh, build.py, pdf.py, epub_reflow.py, epub.css, check.py, reader_qa.py. O pipeline não instala dependências nem consulta a rede. Todos os títulos e links derivam do original, a capa é vetorial e reaproveitada pelo EPUB como imagem. O colofão é comum. PDF e EPUB são gerados do mesmo texto montado em `interno/livro.md`. Sob as versões listadas uma segunda execução reproduziu os dois arquivos byte a byte.

## Evidências

- `manifesto.json`: SHA Git e SHA256 das fontes, títulos e dois artefatos.
- `verificacao.json`: PDF A5, sumário e referências navegáveis, trajetória ficcional integral comparada por texto, blocos de consulta e bibliografia confrontados. EPUB: conteúdo visível integral, espinha, IDs, links e quadro sem perda.
- `verificacao-leitor.json`: testes em quatro larguras do leitor, com 125% em 320 px, sumário, capítulo final, viradas reais para consulta, exercícios/respostas, quadro e referências.
- `visual/`: renderizações internas, examinadas por amostragem. Não confundir teste de Chromium com Android físico, ou inspeção editorial de conteúdo com teste de aprendizagem humana.

PDF: `ac215004c2c3c13b8a9ac1cffecc2690719367b6f3ee980347cda0291500907f` (319.283 bytes, 92 páginas A5). EPUB: `13c09b78be35d19a398402a88570382548c4f7532575f855fbec3c74e47bcd62` (105.397 bytes). Original montado com colofão: `398be662ac3ab9c8e6cee9b73429c457a17574e86fa91cb0f5b7d52a0f69e265`.
