# Análise exploratória

Notebook completo: [`eda/eda_tp3.ipynb`](../eda/eda_tp3.ipynb). É o único notebook do projeto e reúne as etapas do TP1, do TP2 e do TP3.

## Etapas

| Seção | Conteúdo | Entrega |
|---|---|---|
| 1.1 a 1.5 | Compreensão do problema, inspeção, qualidade, limpeza e análise univariada | TP1 |
| 1.6 e 1.7 | Análise multivariada, testes de Mann-Whitney, outliers e anomalias | TP2 |
| 1.8 | Testes de independência e hipóteses sobre as intenções | TP1 |
| 1.9 | Documentação e conclusões do EDA | TP2 |
| 2 | Regressão linear do número de palavras: R², RMSE, coeficientes, residual plot e Q-Q plot | TP3 |
| 3 | Formalização do problema de classificação e distribuição das classes | TP3 |
| 4 | Conclusões do TP3 | TP3 |

## Principais conclusões

- **Os valores ausentes são estruturais.** Resolução, tempo de resolução e nota de satisfação só existem para os 32,7% de chamados fechados. Não foram imputados.
- **Dois campos temporais são inconsistentes.** Em cerca de metade dos chamados fechados a resolução antecede a primeira resposta. `First Response Time` e `Time to Resolution` foram descartados como features.
- **Nenhum metadado prediz a intenção.** Qui-quadrado de `Ticket Type` contra assunto, prioridade, canal, gênero e produto devolve p > 0,45 em todos os casos.
- **O texto também não discrimina o rótulo.** A frase de abertura da descrição é independente de `Ticket Type` (p = 0,37).
- **Regressão linear:** o número de palavras é explicado só pela estrutura do texto (R² = 0,155; RMSE de 8,15 palavras contra 8,87 da baseline). Metadados explicam zero. Os resíduos são assimétricos, bimodais e heterocedásticos.
- **Classes balanceadas:** 19,3% a 20,7% por intenção; o teste de aderência não rejeita a uniforme (p = 0,11). Baseline de 20,7%.

## Hipóteses

1. **A intenção não é inferível a partir dos metadados do chamado.**
2. **A demanda técnica parece dominante, mas é efeito da taxonomia** (revisada no TP3). O TP1 afirmava que os seis assuntos mais frequentes eram todos técnicos; o recálculo mostrou que não. Os 62,5% de chamados técnicos equivalem à fração de assuntos técnicos na taxonomia (10 de 16).
3. **A intenção é expressa de forma curta, padronizada e centrada no produto.** Mediana de 51 palavras, desvio de 8,6.
4. **A insatisfação não discrimina a intenção.** Nota quase uniforme entre 1 e 5, só para chamados fechados.

## Limitação registrada

A independência estatística observada é consistente com a natureza sintética do dataset: rótulos e metadados parecem ter sido sorteados sem relação com o texto. O vocabulário e a taxonomia continuam realistas, mas a expectativa de desempenho do classificador deve ser comparada com a baseline de 20,7%.
