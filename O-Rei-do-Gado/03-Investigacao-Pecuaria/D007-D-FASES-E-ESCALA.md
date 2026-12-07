# D007-D | Cria, recria e terminação: bancada contabilizável em três escalas

Ferramenta fictícia de comparação, sem indicar qual fase escolher, investimento, patrimônio pessoal ou protocolo de manejo. Não é ciclo zootécnico recomendado, cotação ou avaliação de operação real. Nenhum animal ou dinheiro real integrou o teste. Preparar resposta sem ler a saída do programa; comparar de novo após a contraprova.

## O que a fase muda no problema

**Cria** acompanha matrizes e crias; neste exercício a matriz já está em guarda no início e não sai no horizonte, e os nascimentos entram no controle físico antes de eventual saída comercial de crias. **Recria** acompanha crescimento após desmame; aqui começa com animais adquiridos, alguns podem permanecer e os demais saem ainda como produto de recria. **Terminação** tem como objetivo obter animais terminados para venda; aqui há animais comprados e custo do ciclo antes da entrega. Estabelecimentos podem combinar fases, prestar atividades sob arranjos diferentes ou não ampliar; estas três colunas independentes **não** são etapas que a mesma cabeça tem de percorrer nem cases equiparados por produto, peso, estrutura ou risco.

### Duas fontes primárias brasileiras: recortes analíticos, não calibração

- **R016**, Garcia et al. (2017), [DOI 10.1590/1678-4162-9194](https://doi.org/10.1590/1678-4162-9194), [Métodos e Tabelas 1–2 e 4](https://www.scielo.br/j/abmvz/a/XW3ZFXBH5z7RThcPWntW5gd/). Três sistemas de cria em MG/SP/RJ, visitas periódicas e registros de 2012–2014; T2 distingue categorias e estoques inicial e final, e os métodos distinguem vendas durante o período e valor estimado de ativos ao final para avaliação. A T4 compara sensibilidades a mudanças de premissas em cada sistema, não mede o que vai acontecer num novo estabelecimento. Uso aqui: verificar **estoque físico e recebimento em colunas separadas**, com categoria e data. Um ativo estimado na avaliação não prova o crédito disponível. As operações já estruturadas não representam entrada do leitor, e nenhum preço, coeficiente ou prazo dos casos parametriza a bancada.
- **DEE18**, Lopes et al. (2013), [DOI 10.1590/S0034-737X2013000400004](https://doi.org/10.1590/S0034-737X2013000400004), [Materiais e Métodos e Tabelas 2, 4–5](https://www.scielo.br/j/rceres/a/hCnp3vzBxXmRVJcmBCcxcjm/?format=html). Dois confinamentos de MG, dados em 2009, com entradas e saídas em datas diferentes. Inventário por grupos e cadernetas de receitas/despesas; os autores separam custo operacional efetivo, custo operacional total e custo total. A quantidade produzida conjunta com preço/custos de cada unidade mudou os contrastes entre os locais; T5 não aponta para um único ponto de equilíbrio replicável. Uso aqui: **não inferir rentabilidade pela sobra depois dos desembolsos de um lote** nem misturar um custo unitário da fase em escopos distintos. Não tratar estudo observacional em confinamento como teste da recria autônoma ou da terminação catarinense. A recria abaixo é variante didática delimitada, sem parâmetro de campo verificado.

Nenhum dos dois estudos valida comparabilidade causal entre fases ou escala. Seus objetos são distintos, de épocas e locais diferentes. Já existem no acervo; reconsulta não soma dois novos registros.

## Dados e régua do exercício

**UM** é unidade monetária inventada. Escalas 1, 10 e 100 são números de matrizes iniciais na cria ou do lote comprado em recria/terminação. “Madura” é apenas o cenário sintético de 100 com equipe e estrutura já disponíveis; não é definição de porte, resultado de crescimento ou prova de que uma pessoa possa ter cem. Não escolher fase por comparar saldos de estruturas e produtos diferentes. Caixa inicial é um valor assumido por linha, não patrimônio do leitor. Infraestrutura, aquisição anterior das matrizes, compromissos fora da ficha, remuneração familiar, impostos, dívida, custo de oportunidade, depreciação e valor dos animais retidos estão **fora** da cobertura simplificada. Sem esses dados não há resultado integral. O preço por unidade vendida é líquido de deduções nesta simulação; não subtrair de novo. Estoque em cabeças, recebível e caixa nunca se somam como disponibilidade.

1. Janela 0: caixa inicial e inventário de abertura; compra paga na abertura em recria/terminação (100 ou 160 UM por cabeça), cria sem compra nessa janela. Abertura por patamar: 280, 2.600 ou 26.000 UM.
2. Janelas 1 a 8: parcelas de **despesas assumidas do ciclo** vencem mesmo depois da venda, sem representar consumo de um animal já saído. Cada parcela é `k×n+4`, com k de 10, 8 e 12 para C/R/T. Em 4, nascimentos observados na cria; em 5, perdas fictícias; em 6, saída efetiva vendida nesta hipótese. A numeração de janelas é só calendário de papel, não duração biológica nem calendário comercial típico. Perda = baixa física sem receita, sem instrução de manejo.
3. Cenário base: preço líquido C/R/T 165/235/315 por cabeça vendida, crédito em 7 **depois** da saída de caixa que já vence naquela janela. Variante preço: reduzir 30 por cabeça mantendo prazo, quantidades e despesas. Variante prazo: sem mudar preço, simular crédito apenas em 9, depois do fechamento de 8. São cenários separados. Se faltar caixa para vencimento, marcar falta **projetada** e não representar despesa efetivamente paga sem cobertura. Crédito só existe no caixa quando entrou e foi conciliado na hipótese.
4. Conciliar `estoque final = inicial + compras + nascimentos − perdas − saídas`; aqui as únicas saídas não relacionadas a perda são vendidas. Nas linhas de cria, final inclui matrizes ainda sob guarda. Uma transferência interna num sistema combinado seria saída de um centro e entrada de outro, com efeito físico zero no conjunto e sem venda/cobrança externa; nunca contar o mesmo animal como duas vendas. Se as vendas forem zero, não dividir custos por unidades vendidas. Não usar saldo final de caixa como lucro.
5. `Diferença simplificada` = vendas líquidas reconhecidas na hipótese menos desembolsos previstos (não considera estoque retido, custos não caixa nem retificações). Em 8, `caixa projetado + recebível = abertura − desembolsos + vendas` vale pela hipótese fechada de crédito integral posterior sem outros eventos; a soma é **teste de conciliação**, não dinheiro utilizável. Se atraso implica novo custo, desconto, inadimplência ou obrigação fora da janela, descartar a igualdade simplificada e reconstruir.

| Patamar/fase | Inicial + compra + nasc. − baixa − saída = final | Desembolso assumido | Total vendido base / caixa base em 8 | Caixa projetado em 8 com preço menor | Saldo projetado / recebível em 8 no atraso |
|---|---:|---:|---:|---:|---:|
| 1 C | 1 + 0 + 1 − 0 − 1 = 1 | 112 | 165 / 333 | 303 | 168 / 165 |
| 1 R | 0 + 1 + 0 − 0 − 1 = 0 | 196 | 235 / 319 | 289 | 84 / 235 |
| 1 T | 0 + 1 + 0 − 0 − 1 = 0 | 288 | 315 / 307 | 277 | **−8 / 315** |
| 10 C | 10 + 0 + 8 − 0 − 7 = 11 | 832 | 1.155 / 2.923 | 2.713 | 1.768 / 1.155 |
| 10 R | 0 + 10 + 0 − 0 − 9 = 1 | 1.672 | 2.115 / 3.043 | 2.773 | 928 / 2.115 |
| 10 T | 0 + 10 + 0 − 0 − 10 = 0 | 2.592 | 3.150 / 3.158 | 2.858 | 8 / 3.150 |
| 100 C | 100 + 0 + 82 − 2 − 72 = 108 | 8.032 | 11.880 / 29.848 | 27.688 | 17.968 / 11.880 |
| 100 R | 0 + 100 + 0 − 2 − 92 = 6 | 16.432 | 21.620 / 31.188 | 28.428 | 9.568 / 21.620 |
| 100 T | 0 + 100 + 0 − 1 − 98 = 1 | 25.632 | 30.870 / 31.238 | 28.298 | 368 / 30.870 |

**Ação do leitor:** reproduzir as linhas de 10 C e 100 R; localizar as cabeças retidas e explicar por que não viram recebível nem caixa. Os saldos da tabela são projeções do cenário, não extratos. Na variante 1 T de atraso, −8 não é saldo realizado nem pressupõe pagamento parcial, empréstimo ou cheque especial: é a falta se todas as parcelas vencidas forem consideradas. Em 1 T, base `315−288=27` e caixa em 8 = 307; após queda de preço `285−288=−3`, mas não falta caixa nas janelas estipuladas e caixa final permanece 277 graças à abertura. No atraso, a diferença do negócio permanece 27 **se** 315 forem efetivamente pagos em 9 sem custo adicional, mas em 8 falta cobrir 8. Não sugerir financiar ou seguir como se a falta estivesse resolvida. Uma resposta aceitável separa natureza (resultado vs calendário), identifica o dado faltante e testa alternativa de escala, data ou não assumir compromisso em papel; guarda anterior e vencimentos não deixam de existir. Contraprova extra: retirar uma venda do exercício antes de sair o animal reduz o recebível e mantém uma cabeça em estoque; não é simplesmente alterar o mês do crédito. Encaminhar para revisão antes de usar com pessoas.

## Reproduzir

Copie o bloco inteiro para um console JavaScript sem dados reais ou execute como arquivo com Node.js. A tabela acima veio das mesmas entradas, e a conferência executada em motor JavaScript gerou 27 linhas com as identidades de estoque/caixa abaixo verificadas. Os negativos são projeções condicionais, não transações.

```javascript
const sat = [
  [1,280,1,0,1,0,1,0,1],
  [10,2600,8,0,7,0,9,0,10],
  [100,26000,82,2,72,2,92,1,98],
];
const fases = [["C",0,10,165],["R",100,8,235],["T",160,12,315]];
const out = [];
for (const [n,ini,b,lc,sc,lr,sr,lt,st] of sat) {
  for (const [j,[fase,pu,k,p]] of fases.entries()) {
    const compra = j ? n : 0, primeiras = j ? 0 : n, nasc = j ? 0 : b;
    const perda = [lc,lr,lt][j], venda = [sc,sr,st][j], parcela = k*n+4;
    for (const [caso,preco,recebe] of [["base",p,7],["preco",p-30,7],["prazo",p,9]]) {
      let estoque = primeiras, caixa = ini, aReceber = 0, minimo = caixa, mesFalta = null;
      const trilha = [];
      for (let m=0; m<=9; m++) {
        if (m===0) { estoque += compra; caixa -= pu*compra; }
        if (m>=1 && m<=8) caixa -= parcela;
        if (m===4) estoque += nasc;
        if (m===5) estoque -= perda;
        if (m===6) { estoque -= venda; aReceber += venda*preco; }
        // Conferir liquidez antes de crédito de fim da janela.
        minimo = Math.min(minimo, caixa);
        if (caixa<0 && mesFalta===null) mesFalta = m;
        if (m===recebe) { caixa += aReceber; aReceber=0; }
        if (estoque<0 || aReceber<0) throw Error("Fluxo impossível");
        trilha.push([m, estoque, caixa, aReceber]);
      }
      const [,final,saldo8,direito8] = trilha[8];
      const custo = pu*compra+8*parcela;
      if (final !== primeiras+compra+nasc-perda-venda) throw Error("Estoque não concilia");
      if (saldo8+direito8 !== ini-custo+preco*venda) throw Error("Fluxo não concilia");
      if (trilha[9][2] !== ini-custo+preco*venda) throw Error("Crédito não concilia");
      out.push({n,fase,caso,final,custo,contribuicao:preco*venda-custo,
        minimo,mesFalta,saldo8,direito8,saldo9:trilha[9][2]});
    }
  }
}
if (out.length!==27) throw Error("Esperados 27 cenários");
const fac = (n,f,c) => out.find(x=>x.n===n && x.fase===f && x.caso===c);
if (fac(1,"T","base").saldo8!==307 || fac(1,"T","preco").contribuicao!==-3 ||
    fac(1,"T","prazo").saldo8!==-8 || fac(1,"T","prazo").direito8!==315 ||
    fac(100,"R","base").final!==6 || fac(10,"C","base").final!==11) {
  throw Error("Contraprova não reproduzida");
}
console.table(out);
```

**Conferência da coordenação:** as nove linhas e as três variantes (27 resultados) foram recalculadas por equações separadas da implementação de referência. A tabela fechou, incluindo 10 C com 11 cabeças finais e 100 R com 6; o cálculo não valida preços, despesas, diferenças entre fases ou escolha real. Revisão externa de uso e identificação de custos ausentes pendentes.
