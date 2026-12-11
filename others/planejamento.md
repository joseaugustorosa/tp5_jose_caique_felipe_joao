# Planejamento: modelo de classificação e teste adversarial

Documento de planejamento do TP3 para as próximas etapas (TP4 e TP5). A formalização do problema e a análise que sustenta estas escolhas estão nas seções 1.8, 3 e 4 do notebook [`eda/eda_tp3.ipynb`](../eda/eda_tp3.ipynb).

## Problema

| Item | Definição |
|---|---|
| Pergunta | Dado o texto de uma mensagem de atendimento ao cliente, qual é a intenção do usuário? |
| Entrada (X) | Texto da mensagem (`Ticket Description`, com `{product_purchased}` trocado pelo produto) |
| Alvo (y) | `Ticket Type`, 5 classes: `Billing inquiry`, `Cancellation request`, `Product inquiry`, `Refund request`, `Technical issue` |
| Tipo | Classificação supervisionada multiclasse |
| Distribuição | Balanceada: 19,3% a 20,7% por classe. Baseline da classe majoritária: 20,7% de acurácia |

## 1. Modelo candidato

**Modelo principal: Regressão Logística multinomial** (`sklearn.linear_model.LogisticRegression`).

Por que é adequado:

- **Funciona bem com texto vetorizado.** A contagem de palavras gera milhares de colunas esparsas. Modelos lineares lidam bem com essa forma de dado e treinam em segundos com 8.469 exemplos.
- **Devolve probabilidade por classe.** A saída softmax dá P(intenção | texto) para cada uma das 5 classes. Esse valor alimenta o campo `confidence` de `POST /predict` e permite mandar casos de baixa confiança para um atendente.
- **É interpretável.** Cada classe tem um peso por palavra. Isso mostra quais termos levam a cada intenção e ajuda a detectar se o modelo está aprendendo nomes de produto em vez de intenção (hipótese H3 do EDA).
- **Poucos hiperparâmetros.** O principal é `C` (força da regularização), que controla overfitting. Com classes balanceadas, não é preciso `class_weight`.

**Modelo de comparação: SVM linear** (`sklearn.svm.LinearSVC`). É uma referência forte em classificação de texto, mas não devolve probabilidade diretamente (exigiria calibração), por isso fica como comparação e não como modelo da API.

**Referências mínimas:** `DummyClassifier` com a classe majoritária (20,7%) e com sorteio estratificado (cerca de 20%). Um modelo só será aceito se superar essas referências.

**Avaliação planejada:**

- Divisão treino/teste 80/20 estratificada, com semente fixa.
- Validação cruzada estratificada de 5 folds no treino para escolher `C` e os parâmetros do vetorizador.
- Métricas: F1 macro (principal), acurácia, precisão e recall por classe e matriz de confusão.
- Vetorizador e modelo dentro do mesmo `Pipeline`, para o vocabulário ser aprendido só com o treino de cada fold (evita vazamento).

**Risco já conhecido.** O EDA mostrou que os rótulos são estatisticamente independentes do texto neste dataset sintético (seção 1.8 do notebook). É possível que nenhum modelo supere a baseline. Nesse caso, o resultado será documentado como limitação dos dados, com as métricas reais, e não escondido.

## 2. Representação do texto: CountVectorizer

**Como funciona.** O `CountVectorizer` separa o texto em termos, monta um vocabulário com o conjunto de treino e transforma cada mensagem em um vetor com a contagem de cada termo (matriz esparsa). É essa matriz que entra na Regressão Logística.

**Configuração inicial:**

| Parâmetro | Valor | Motivo |
|---|---|---|
| `lowercase` | `True` | "Refund" e "refund" viram o mesmo termo |
| `ngram_range` | `(1, 2)` | Bigramas capturam expressões como "money back" e "not working", que uma palavra sozinha não representa |
| `min_df` | `2` | Remove termos que aparecem em uma única mensagem (erros de digitação, ruído) |
| `max_df` | `0.9` | Remove termos presentes em quase todas as mensagens, como as frases fixas do template ("please assist") |
| `stop_words` | `None` | A lista padrão do scikit-learn remove "not" e "no", que mudam o sentido do pedido. A remoção será testada como variação, não como padrão |

**Por que o CountVectorizer:**

- **Simples, determinístico e interpretável.** Cada coluna é um termo, o que combina com a leitura dos pesos da Regressão Logística.
- **Adequado ao tipo de texto.** As mensagens são curtas e padronizadas (mediana de 51 palavras, hipótese H3). Contar termos e bigramas captura o vocabulário de cada intenção sem o custo de representações mais pesadas.
- **Integração direta.** Gera matriz esparsa, que a Regressão Logística e o SVM linear aceitam sem conversão, e entra em um `Pipeline` junto com o modelo.
- **Já validado no projeto.** A seção 3.3 do notebook usa o mesmo vetorizador (1.580 termos com `min_df=5`).

**Limitações aceitas:** ignora a ordem das palavras além dos bigramas, não reconhece sinônimos e descarta termos que não estavam no treino. Mensagens longas pesam mais por terem contagens maiores. O `TfidfVectorizer` fica registrado como comparação futura.

**Cuidados de segurança na integração com a API:**

- O vetorizador e o modelo serão salvos juntos (um único `Pipeline`) e carregados de um caminho fixo do servidor. Arquivos `joblib`/`pickle` executam código ao serem carregados, então nunca virão de entrada do usuário.
- O limite de 2.000 caracteres do `PredictRequest` também limita o custo da vetorização por requisição.
- `model_version` passará a identificar o modelo treinado, substituindo `stub-0.0.0`.

## 3. Alvo para o teste adversarial (TP4/TP5)

| Item | Valor |
|---|---|
| URL ou IP da API da equipe | **PENDENTE: a equipe preenche com o endereço do deploy antes do TP4** |
| Documentação interativa | `<URL acima>/docs` |
| Escopo autorizado | `GET /health`, `POST /auth/token`, `POST /predict`, `GET /predictions`, `GET /predictions/{id}`, `GET /docs`, `GET /openapi.json` |
| Fora do escopo | Ataques de negação de serviço ou volumétricos, infraestrutura do provedor de hospedagem, outros serviços no mesmo host e engenharia social |
| Código-fonte de referência | Este repositório |

Antes de expor a API como alvo, a equipe deve definir `SECRET_KEY` por variável de ambiente (sem usar o valor padrão de `config.py`) e trocar as senhas de exemplo documentadas no README.
