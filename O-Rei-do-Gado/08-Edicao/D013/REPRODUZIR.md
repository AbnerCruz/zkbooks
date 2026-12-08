# D013 — produção e verificação da edição privada

Fonte congelada: `dd4944c4eb13663c95208c2d32db7603820a9b6e`, `O-Rei-do-Gado/07-Manuscrito/D013/`. Extraia exatamente os seis arquivos desse commit (preserve os bytes) em `input/` e ponha `source-lock.json` junto. `build.py` confronta os blobs Git e a ordem antes de montar o volume; não inclui nenhum outro arquivo do repositório. Metadados separados não autorizam publicação; nenhum formato proprietário foi criado.

```sh
./build.sh final 2026-12-08 dd4944c4eb13663c95208c2d32db7603820a9b6e \
 input/NARRATIVA.md input/CONSULTA-ACESSO.md input/CONSULTA-ANIMAIS.md \
 input/CONSULTA-OPERACAO.md input/CONSULTA-EXERCICIOS.md input/REFERENCIAS.md
python check.py final
python reader_qa.py final --reader /seu/foliate-js --chromium /seu/chromium
```

Dependências de produção: Pandoc, Python/shell/ReportLab/lxml/pypdf/PyMuPDF, Poppler e fontes Noto Serif, Noto Serif Display, Noto Sans e DejaVu Sans. Leitor: Foliate JS `78914aef4466eb960965702401634c2cb348e9b1`, Chromium 158.0.8127.0 (binário empacotado em `@sparticuz/chromium@158.0.1`), Playwright; servidor local, bloqueio de tráfego HTTP externo do leitor. Não é teste de importação WeBook, Android físico ou campo.

A segunda execução produziu PDF e EPUB idênticos byte a byte. PDF A5 98 páginas, 46 marcadores, 90 links internos, 34 URLs distintas, narrativa integral em paridade e 134 blocos de consulta conferidos. Inspeção visual das 31 páginas selecionadas pelo teste mais a 73 (continuação do quadro). EPUB: 14 XML, 120 links internos, conteúdo em paridade integral e quadro em formato refluível com nove valores. Navegação e sequência do último parágrafo para consulta nas telas 320×680 (125%), 390×770, 770×390 e 1100×820, sem erro JS. Inspeção visual de amostras nos dois tamanhos estreitos; travessia em 10/5/6/3 viradas reais. Relatórios em JSON nesta pasta. 

| Saída | Bytes antes de upload | SHA256 |
|---|---:|---|
| PDF | 331662 | `65af7a1a3b8abd42ff01fdea629e2fac4e1f376407da04a16acd511798e7542b` |
| EPUB | 109460 | `abbb5ef828c778854dda1d17b252d04774ea785572b444eb9bf732e6c4a212f6` |
| ZIP da fonte portável | 54770 | `86e01ed1206e105627ee76464b7fe17198bc221c305bbd1e5d3ebed0b01df096` |

ZIP: `O-Rei-do-Gado.md` corresponde byte a byte a `final/interno/livro.md` montado na receita; `metadados.json` corresponde ao arquivo `metadados-editoriais.json` daqui. Entradas sem dados pessoais ou relatório editorial; pacote testado em extração/leitura com CRC e SHA. Não publicar a edição nem inferir autoria pessoal, direitos de distribuição ou ISBN com base nos metadados técnicos.
