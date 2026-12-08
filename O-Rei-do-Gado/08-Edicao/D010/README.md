# Registro de edição D010 — candidata integral

**Fonte congelada:** [`7c3f8342b486fe842d981cb2e8a52da1b27f4cb4`](https://github.com/AbnerCruz/zkbooks/tree/7c3f8342b486fe842d981cb2e8a52da1b27f4cb4/O-Rei-do-Gado). Entregue no ChatGPT privado em 07/12/2026, horário de Brasília. PDF A5 e EPUB da mesma fonte, em volume único. A candidata tem começo, meio e fim; a capa ainda indica revisão integral de escopo, não edição definitiva.

- 28 capítulos e cinco passagens interpostas no corpo; a narrativa conclui o arco de Lia na parte VI. O falso encerramento de C10 foi removido. As contas completas de água/reserva e caixa por data foram movidas para a consulta, com condições preservadas. Casos documentados, caderno, respostas, glossário e referências ficaram após a narrativa.
- Leitor Sol alto não autor percorreu Como ler, C1–28 e cinco interpostos, Consulta, Cenas de cálculo completas, Casos, Glossário, Caderno e respostas e Referências no ponto `1d29496`; cotejou mapa, razão/matriz e 73 links relativos (65 destinos Git, quatro fragmentos). Isso não é leitura de cada ficha ou teste dos destinos externos. Foram conferidos ao congelar: cortes D009 focais em C11–14, os dois limites de observação/recebimento nas cenas condensadas, origem numérica da progressão 7→16, alçada do cancelamento e título da publicação de Forster.
- Validação da exportação: leitor de PDF por páginas e árvore de navegação, inspeção visual amostral incluindo capa/sumário, início do arco de terra, página final narrativa, Consulta, casos e notas. EPUB por manifesto, ordem, XML e destinos internos; não houve teste em aplicativo no aparelho do proprietário nem teste humano de campo.
- Pendências: conferir cobertura aplicável de todas as competências D007 e a articulação das fichas com os novos arcos, cruzar o volume em leitor EPUB real quando disponível, registrar limites/possíveis ajustes antes do aceite integral G9–G11. Não declarar validação humana, clínica ou patrimonial.

## Exportação e verificações reproduzíveis

Use checkout no SHA congelado, copie os `.md` de `O-Rei-do-Gado/07-Manuscrito` para `src/` neste diretório (os arquivos fora do percurso não são incluídos) e execute `./build.sh 7c3f8342b486fe842d981cb2e8a52da1b27f4cb4`, depois `python qa.py`. Ferramentas: Pandoc 3.1.11.1, Python com lxml, ReportLab, fitz/PyMuPDF, Poppler (pdftoppm), fontes Noto Serif e DejaVu. `manifesto-sumario.json` mostra os títulos da versão, incluindo capítulos e seções sem listar cada ficha como capítulo.

```text
PDF 281 47 317 133 {'Lia separou as contas do mês': [6], 'A menor sombra': [3, 75], 'A quinta-feira de Adélia': [3, 87], 'O chão e o prazo': [3, 99], 'O caminhão das oito': [3, 112], 'Casos documentados': [3, 4, 5, 259, 280], 'Caderno de decisões': [3, 4, 266], 'Glossário': [4, 276], 'Referências e notas': [3, 280], 'Duas propostas em datas diferentes': [127]}
EPUB 20 XML 205 destinations errors= 0
Paridade PDF/EPUB 46 títulos, volume único, formatos e ordenação verificados
1eb0eb3951f211be8e845285a8e17fefb735966d061fd98027a3e0c214120c60  O-Rei-do-Gado-volume-unico.pdf
55e3c0ab6c1b1a588446d691c9a530dcc1c748f01ef9d6a1741b318da0ec8fcb  O-Rei-do-Gado-volume-unico.epub
```

## Revisão de consulta, segunda entrega

07/12/2026, Brasília. Fonte `2d13821ad6ec47bf4e6d9504c4e8dfb10487a71c`; o corpo dos capítulos permaneceu igual à candidata inicial. Alteradas doze fichas/seções da consulta, conforme [matriz D007](../../MATRIZ-D007-COBERTURA.md). Exportados PDF A5 de 294 páginas e EPUB. Navegação paritária com 46 títulos; 350 links no PDF, 133 destinos internos verificados; 205 destinos locais EPUB sem erros nos 20 documentos XML. Também abrimos o EPUB com extrator textual e recuperamos três variantes novas, e conferimos amostra visual das páginas de crédito, balanço e conciliação. O aparelho do leitor não foi testado. Os nomes de arquivos acrescentam `-revisado`; o método é o mesmo, e o SHA da fonte é o deste parágrafo. Ambos enviados no chat, sem substituir os arquivos anteriores.

```text
7776b42f32cde21afe2196b12b880021908baff82b245f5fa742d3c8ecd4f682  O-Rei-do-Gado-volume-unico-revisado.pdf
643dcc999e1bc409d9ccb0f18f93bbc89e5c9ae51f5efc2d517705418a6efcb0  O-Rei-do-Gado-volume-unico-revisado.epub
```

## R4 | Leitura real da candidata R2, e um defeito em tela estreita

Abrimos exatamente o EPUB deste registro, com hash conferido, no leitor demonstrativo [Foliate JS, revisão 78914ae](https://github.com/johnfactotum/foliate-js/tree/78914aef4466eb960965702401634c2cb348e9b1) servido localmente, sem tráfego externo de leitura. Chromium Headless Shell 158.0.8127.0, pacote Sparticuz 158.0.1. Duas janelas de leitura: 390 × 770 e 1100 × 820. Em ambas, o leitor carregou 46 títulos, navegou pelo sumário ao cap. 28, avançou uma página, abriu Consulta e seguiu o link do próprio livro a “Quanto custa uma cria?”, com o título visível. Não houve erro JavaScript no fluxo amostrado. Inspeção visual de cap. 28 e ficha tocada em 390.

**Falha reproduzida:** na Consulta, a tabela de seis colunas de “Escala e continuidade”, em “Primeira rodada | Dois volumes e três caminhos”, tem aproximadamente 790 px e perde colunas à direita em 390 px; a captura confirma o corte. Em 1100, coube na amostra. Navegação passou; legibilidade da tabela estreita, não. Este leitor roda no navegador, não no app nem no celular do proprietário. Não houve teste com leitores nem correção no EPUB já entregue. Próxima verificação: testar uma apresentação estreita que preserve todos os rótulos, dados e agrupamentos e auditar as tabelas largas, não só este exemplo.

[Prova automatizada](leitor-foliate.py) e [saída observada](leitor-r2-resultado.json). Com Python/Playwright, clone o Foliate JS no SHA acima e rode `python leitor-foliate.py ARQUIVO.epub FOLIATE_JS CHROMIUM DIRETORIO_DE_CAPTURAS` (hash R2 por padrão; quinto argumento opcional para uma cópia de bancada). As capturas ficam fora do Git. A medida de largura e a captura, não um código de retorno, discriminam a regressão; não tratar fechamento de G11 como consequência deste teste.
