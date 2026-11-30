# Resultado dos testes funcionais (Etapa 5)

Gerado por `avaliacao/testes_funcionais.py` em 29/11/2026 22:56.

## Resumo por grupo

| Grupo | Casos | Aprovados | Taxa |
|---|---|---|---|
| Entrada válida | 13 | 13 | 100% |
| Inválida: erro léxico | 4 | 4 | 100% |
| Inválida: erro sintático | 12 | 12 | 100% |
| Inválida: validação da entrada | 5 | 5 | 100% |
| Caso de borda | 5 | 5 | 100% |
| **Total** | **39** | **39** | **100%** |

## Casos

| ID | Grupo | Entrada | Esperado | Observado | Status |
|---|---|---|---|---|---|
| CT-01 | Entrada válida | `x = 10` | AST Atribuicao(=) com Identificador e LiteralInteiro | Sucesso; 3 tokens; topo: Atribuicao | aprovado |
| CT-02 | Entrada válida | `x = 1 + 2 * 3` | '*' é filho de '+' (precedência) | Sucesso; 7 tokens; topo: Atribuicao | aprovado |
| CT-03 | Entrada válida | `x = (1 + 2) * 3` | '+' é filho de '*'; parênteses não viram nós | Sucesso; 9 tokens; topo: Atribuicao | aprovado |
| CT-04 | Entrada válida | `x = 10 - 3 - 2` | associatividade à esquerda: (10 - 3) - 2 | Sucesso; 7 tokens; topo: Atribuicao | aprovado |
| CT-05 | Entrada válida | `x = -3.5` | OperacaoUnaria(-) com LiteralReal | Sucesso; 4 tokens; topo: Atribuicao | aprovado |
| CT-06 | Entrada válida | `ok = x >= 10` | OperacaoRelacional(>=) | Sucesso; 5 tokens; topo: Atribuicao | aprovado |
| CT-07 | Entrada válida | `if x > 0:↵    y = 1↵` | nó Se com condição e bloco | Sucesso; 8 tokens; topo: Se | aprovado |
| CT-08 | Entrada válida | `if x > 0:↵    y = 1↵else:↵    y = 2↵` | Se com blocos então e senão | Sucesso; 13 tokens; topo: Se | aprovado |
| CT-09 | Entrada válida | `while i < 3:↵    i = i + 1↵` | nó Enquanto | Sucesso; 10 tokens; topo: Enquanto | aprovado |
| CT-10 | Entrada válida | `while i < 10:↵    if i == 5:↵        print(i)↵    i = i + 1↵` | blocos aninhados: Se e Atribuicao no corpo | Sucesso; 19 tokens; topo: Enquanto | aprovado |
| CT-11 | Entrada válida | `def soma(a, b):↵    return a + b↵` | Funcao(soma) com parâmetros e Retorno | Sucesso; 12 tokens; topo: Funcao | aprovado |
| CT-12 | Entrada válida | `def dobro(n):↵    return n * 2↵total = 0↵i = 1↵while i <= 3:↵    to...` | 5 comandos de topo na ordem do código | Sucesso; 49 tokens; topo: Funcao, Atribuicao, Atribuicao, Enquanto, Se | aprovado |
| CT-13 | Entrada válida | `x = 1 + 2` | posição do nó '+' igual à do token '+' | Sucesso; 5 tokens; topo: Atribuicao | aprovado |
| CT-40 | Inválida: erro léxico | `x = 12abc` | erro léxico 'Literal numérico malformado' em L1:C5 | Erro léxico L1:C5 — Literal numérico malformado: '12abc' (um nome n... | aprovado |
| CT-41 | Inválida: erro léxico | `x = "abc` | erro léxico 'String não fechada' | Erro léxico L1:C5 — String não fechada: "abc (faltou a aspa final n... | aprovado |
| CT-42 | Inválida: erro léxico | `x = @↵y = 2↵` | erro léxico; parser não executado; AST nula | Erro léxico L1:C5 — Caractere não reconhecido: '@' | aprovado |
| CT-43 | Inválida: erro léxico | `x = @` | Caractere não reconhecido: '@' | Erro léxico L1:C5 — Caractere não reconhecido: '@' | aprovado |
| CT-20 | Inválida: erro sintático | `if x > 0` | esperado ':' ao final do if, em L1:C9 | Erro sintático L1:C9 — Esperado ':' ao final do if, mas foi encontr... | aprovado |
| CT-21 | Inválida: erro sintático | `print(1` | esperado ')' | Erro sintático L1:C8 — Esperado ')' para fechar a chamada de 'print... | aprovado |
| CT-22 | Inválida: erro sintático | `x = ` | esperado operando, encontrado fim da linha | Erro sintático L1:C4 — Esperado um operando (número, texto, variáve... | aprovado |
| CT-23 | Inválida: erro sintático | `else:↵    x = 1↵` | 'else' sem 'if' correspondente | Erro sintático L1:C1 — 'else' sem 'if' correspondente. | aprovado |
| CT-24 | Inválida: erro sintático | `x = 1 + * 2` | encontrado '*', coluna 9 | Erro sintático L1:C9 — Esperado um operando (número, texto, variáve... | aprovado |
| CT-25 | Inválida: erro sintático | `if = 5` | dica: palavra reservada não pode ser nome | Erro sintático L1:C1 — Esperado um nome de variável, mas foi encont... | aprovado |
| CT-26 | Inválida: erro sintático | `if x > 0:` | encontrado o fim do código | Erro sintático L1:C10 — O código terminou antes de concluir o if in... | aprovado |
| CT-27 | Inválida: erro sintático | `x = 1↵    y = 2↵` | Indentação inesperada na linha 2 | Erro sintático L2:C1 — Esperado um comando, mas foi encontrado um a... | aprovado |
| CT-28 | Inválida: erro sintático | `if x:↵        y = 1↵    z = 2↵` | Indentação inconsistente na linha 3 | Erro sintático L3:C1 — Indentação inconsistente: o recuo desta linh... | aprovado |
| CT-29 | Inválida: erro sintático | `x = a < b < c` | comparações encadeadas não suportadas | Erro sintático L1:C11 — Comparações encadeadas (ex.: a < b < c) não... | aprovado |
| CT-30 | Inválida: erro sintático | `for i in x:↵    y = 1↵` | 'for' não suportado nesta versão | Erro sintático L1:C1 — A estrutura 'for' não é suportada nesta versão. | aprovado |
| CT-31 | Inválida: erro sintático | `x = 1 +` | campos do contrato presentes e AST nula | Erro sintático L1:C8 — Esperado um operando (número, texto, variáve... | aprovado |
| CT-50 | Caso de borda | `# só comentário↵# outro↵` | sucesso; Programa sem filhos | Sucesso; 0 tokens; topo: (vazio) | aprovado |
| CT-51 | Caso de borda | `print(1)` | AST com 1 comando | Sucesso; 4 tokens; topo: Chamada | aprovado |
| CT-52 | Caso de borda | `x = ((((((((((((((((((((((((((((((((((((((((((((((((((1))))))))))))...` | 50 parênteses aninhados: AST válida | Sucesso; 103 tokens; topo: Atribuicao | aprovado |
| CT-53 | Caso de borda | `x = (((((((((((((((((((((((((((((((((((((((((((((((((((((((((((((((...` | erro de limite de aninhamento (100) | Erro sintático L1:C105 — Aninhamento excede o limite de 100 níveis. | aprovado |
| CT-54 | Caso de borda | `x = 1\r↵y = 2\r↵` | quebras \r\n: AST válida com 2 comandos | Sucesso; 6 tokens; topo: Atribuicao, Atribuicao | aprovado |
| CT-55 | Inválida: validação da entrada | `` | HTTP 400 'O código não pode estar vazio.' | HTTP 400: O código não pode estar vazio. | aprovado |
| CT-56 | Inválida: validação da entrada | ` 	 ↵` | HTTP 400 | HTTP 400: O código não pode estar vazio. | aprovado |
| CT-57 | Inválida: validação da entrada | `x = 1↵x = 1↵x = 1↵x = 1↵x = 1↵x = 1↵x = 1↵x = 1↵x = 1↵x = 1↵x = 1↵x...` | HTTP 400 com mensagem de limite | HTTP 400: O código excede o limite de 5000 caracteres (6000 enviados). | aprovado |
| CT-58 | Inválida: validação da entrada | `123` | HTTP 400 (código não textual) | HTTP 400: O campo 'codigo' deve ser um texto. | aprovado |
| CT-59 | Inválida: validação da entrada | `(corpo text/plain)` | HTTP 400 | HTTP 400 | aprovado |

Casos semânticos (CT-60 a CT-64) não foram executados: a análise semântica ainda não está implementada.
