# Casos de teste — Etapas 4 e 5

Casos definidos **antes** da interpretação dos resultados. Qualquer ajuste posterior deve ser registrado na seção
"Histórico de alterações" ao final, com a justificativa.

- **Origem:** todos os casos foram elaborados pelo autor a partir da gramática documentada no README, salvo indicação.
- **Execução automatizada:** `docker compose exec -e PYTHONPATH=/app backend pytest tests/ -v`
- **Registro dos resultados:** a coluna "Status" será preenchida na Etapa 6 (aprovado / reprovado / pendente), junto com o
  resultado observado, o defeito encontrado e a correção realizada (ver `registro_testes.md`).
- **Arquivo de teste:** `backend/tests/test_parser.py` (P), `backend/tests/test_api_etapa4.py` (A),
  `backend/tests/test_scanner.py` (S, suíte completa do scanner, incluindo os testes da Etapa 3),
  `backend/tests/test_semantico.py` (M), `backend/tests/test_api_etapa5.py` (A5).
- **Relatório por grupo:** `avaliacao/testes_funcionais.py` executa pela API os casos marcados com ✔F e gera
  `avaliacao/resultados/testes_funcionais.md`.

## 1. Casos válidos

| ID | Entrada | Resultado esperado | Análise | Critério | Teste |
|---|---|---|---|---|---|
| CT-01 | `x = 10` | 3 tokens; AST `Programa → Atribuicao(=) → [Identificador x, LiteralInteiro 10]`; sem erros | Léxica + sintática | Correção sintática, correção da AST | P `test_ct01` |
| CT-02 | `x = 1 + 2 * 3` | `*` é filho do `+` (precedência) | Sintática | Correção da AST | P `test_ct02` |
| CT-03 | `x = (1 + 2) * 3` | `+` é filho do `*`; parênteses não viram nós | Sintática | Correção da AST | P `test_ct03` |
| CT-04 | `x = 10 - 3 - 2` | associatividade à esquerda: `(10 - 3) - 2` | Sintática | Correção da AST | P `test_ct04` |
| CT-05 | `x = -3.5` | `OperacaoUnaria(-) → LiteralReal 3.5` | Léxica + sintática | Correção léxica e da AST | P `test_ct05` |
| CT-06 | `ok = x >= 10` | `OperacaoRelacional(>=)` | Sintática | Correção sintática | P `test_ct06` |
| CT-07 | `if x > 0:` + bloco | nó `Se` com condição e `Bloco(então)` | Sintática | Correção sintática | P `test_ct07` |
| CT-08 | `if`/`else` | `Se` com `Bloco(então)` e `Bloco(senão)` | Sintática | Correção sintática | P `test_ct08` |
| CT-09 | `while i < 3:` + bloco | nó `Enquanto` com condição e `Bloco(corpo)` | Sintática | Correção sintática | P `test_ct09` |
| CT-10 | `while` contendo `if` e atribuição | blocos aninhados na ordem correta | Sintática | Correção da AST | P `test_ct10` |
| CT-11 | `def soma(a, b): return a + b` | `Funcao(soma)`, `Parametros[a, b]`, `Retorno` | Sintática | Correção sintática | P `test_ct11` |
| CT-12 | Programa combinado (função, atribuições, while, if/else, chamadas) | 5 comandos de topo na ordem do código | Léxica + sintática | Fluxo completo | P `test_ct12` |
| CT-13 | `x = 1 + 2` | posição do nó `+` igual à do token `+` | Léxica + sintática | Consistência entre visualizações | P `test_ct13` |
| CT-14 | `x = 10` / `def dobro(x): ...` / `print(dobro(x))` | semântica sem erros; escopos `global` e `dobro`; parâmetro `x` sombreia o global | Semântica | Tabela de símbolos, escopos | M `test_sombreamento_de_global_por_local_e_parametro`, ✔F |
| CT-15 | `def fat(n): ... return n * fat(n - 1)` | recursão aceita; símbolos `fat` (função) e `n` (parâmetro) | Semântica | Escopos, funções | M `test_funcao_chamada_depois_do_def_e_recursao`, ✔F |

## 2. Erros léxicos

| ID | Entrada | Resultado esperado | Análise | Critério | Teste |
|---|---|---|---|---|---|
| CT-40 | `x = 12abc` | 1 erro léxico "Literal numérico malformado", linha 1, coluna 5 | Léxica | Detecção de erros | P `test_ct40` |
| CT-41 | `x = "abc` | 1 erro léxico "String não fechada" | Léxica | Detecção de erros | P `test_ct41` |
| CT-42 | `x = @` + `y = 2` (linha 2 válida) | erro léxico; parser **não** executado; `etapas.sintatica = "nao_executada"`; `ast = null` | Léxica + decisão de projeto | Detecção de erros | P `test_ct42` |
| CT-43 | `x = @` | `Caractere não reconhecido: '@'` (formato da Etapa 3 preservado) | Léxica | Regressão | S `test_erro_lexico`, A `test_erro_lexico_mantem_formato_da_etapa3` |

Comentário não fechado: **não se aplica**, pois Python só tem comentários de linha (`#`), que terminam na quebra de linha.

## 3. Erros sintáticos

Python não usa `;` nem `}`; os casos equivalentes são a falta de `:`, a falta de `)` e a indentação incorreta.

| ID | Entrada | Resultado esperado | Análise | Critério | Teste |
|---|---|---|---|---|---|
| CT-20 | `if x > 0` (sem `:`) | esperado `':' ao final do if`, encontrado fim da linha; linha 1, coluna 9 | Sintática | Detecção de erros, clareza das mensagens | P `test_ct20` |
| CT-21 | `print(1` | esperado `')'` | Sintática | Detecção de erros | P `test_ct21` |
| CT-22 | `x = ` | esperado operando, encontrado fim da linha | Sintática | Detecção de erros | P `test_ct22` |
| CT-23 | `else:` sem `if` | mensagem "'else' sem 'if' correspondente" | Sintática | Clareza das mensagens | P `test_ct23` |
| CT-24 | `x = 1 + * 2` | encontrado `'*'`, coluna 9 | Sintática | Detecção de erros | P `test_ct24` |
| CT-25 | `if = 5` | dica: palavra reservada não pode ser nome | Sintática | Clareza das mensagens | P `test_ct25` |
| CT-26 | `if x > 0:` no fim do código | encontrado "o fim do código" | Sintática | Detecção de erros | P `test_ct26` |
| CT-27 | linha recuada sem bloco | "Indentação inesperada", linha 2 | Sintática | Detecção de erros | P `test_ct27` |
| CT-28 | recuo que não volta a um nível anterior | "Indentação inconsistente", linha 3 | Sintática | Detecção de erros | P `test_ct28` |
| CT-29 | `x = a < b < c` | "Comparações encadeadas ... não são suportadas" | Sintática | Indicação de limitações | P `test_ct29` |
| CT-30 | `for i in x:` | "A estrutura 'for' não é suportada nesta versão" | Sintática | Indicação de limitações | P `test_ct30` |
| CT-31 | `x = 1 +` | erro com os campos do contrato (`esperado`, `encontrado`, `dica`, ...) e `ast = null` | Sintática | Contrato de comunicação | P `test_erro_sintatico_tem_campos_do_contrato` |

## 4. Erros semânticos (Etapa 5 — implementados)

Regras e justificativas em [`semantica.md`](semantica.md). Todos os casos abaixo são programas **léxica e
sintaticamente válidos**.

| ID | Entrada | Resultado esperado | Regra | Teste |
|---|---|---|---|---|
| CT-60 | `y = x + 1` sem atribuição anterior de `x` | erro em 1:5, lexema `x` | `IDENTIFICADOR_NAO_DEFINIDO` | M `test_ct60_variavel_usada_sem_atribuicao`, ✔F |
| CT-61 | `r = soma(1)` com `def soma(a, b)` | "tem 2 parâmetro(s) ... chamada com 1 argumento(s)" | `NUMERO_DE_ARGUMENTOS` | M `test_ct61_numero_de_argumentos`, ✔F |
| CT-62 | `r = f(2)` sem `def f` | função não definida | `FUNCAO_NAO_DEFINIDA` | M `test_ct62_funcao_nao_definida`, ✔F |
| CT-63 | `return 1` fora de função | `return` fora de função | `RETORNO_FORA_DE_FUNCAO` | M `test_ct63_return_fora_de_funcao`, ✔F |
| CT-64 | `x = "a" + 1` | tipos incompatíveis no operador `+` | `TIPOS_INCOMPATIVEIS` | M `test_ct64_tipos_incompativeis` (7 variações), ✔F |
| CT-65 | `print(x)` e depois `x = 1` | uso antes da atribuição (cita a linha 2) | `USO_ANTES_DA_ATRIBUICAO` | M `test_uso_antes_da_atribuicao_no_modulo`, ✔F |
| CT-66 | `x = 1`; em `f`: `print(x)` e depois `x = 2` | local lida antes de receber valor | `LOCAL_USADA_ANTES_DA_ATRIBUICAO` | M `test_local_lida_antes_da_atribuicao_mesmo_com_global`, ✔F |
| CT-67 | `r = g(1)` antes de `def g` | função usada antes do `def` | `FUNCAO_USADA_ANTES_DA_DEFINICAO` | M `test_funcao_chamada_antes_do_def`, ✔F |
| CT-68 | `def f(a, a):` | parâmetro repetido, coluna 10 | `PARAMETRO_DUPLICADO` | M `test_parametro_duplicado`, ✔F |
| CT-69 | `x = 3` / `y = x(2)` | chamada de algo que não é função | `NAO_E_FUNCAO` | M `test_chamar_variavel_que_nao_e_funcao`, ✔F |
| CT-70 | `x = 10 / 0` | divisão por zero | `DIVISAO_POR_ZERO` | M `test_divisao_por_zero_literal`, ✔F |
| CT-71 | `y = z + 1` / `w = z * 2` | **um único** erro sobre `z` (sem cascata) | `IDENTIFICADOR_NAO_DEFINIDO` | M `test_sem_cascata_...`, ✔F |
| CT-72 | dois `def f()` | **aviso**; semântica com sucesso | `REDEFINICAO_DE_FUNCAO` | M `test_redefinicao_de_funcao_e_aviso`, ✔F |
| CT-73 | `if x > 0` (erro sintático) | semântica **não executada** (`etapas.semantica = "nao_executada"`) | decisão de projeto | A5 `test_erro_sintatico_nao_executa_semantica`, ✔F |
| CT-74 | `x = 1` e, dentro de `if`, `x = "a"`; depois `y = x + 1` | **sem** erro (tipo `int \| str` vira desconhecido) | sem falso positivo | M `test_variavel_com_tipos_diferentes_nao_gera_falso_positivo` |
| CT-75 | `def f(a): return a + "x"` | **sem** erro (parâmetro de tipo desconhecido) | sem falso positivo | M `test_parametro_tem_tipo_desconhecido_e_nao_gera_erro` |

Redeclaração de **variável**: não se aplica a Python, em que a reatribuição é permitida. A redeclaração verificada é a
de parâmetros (CT-68).

## 5. Casos de borda e validação de entrada

| ID | Entrada | Resultado esperado | Análise | Teste |
|---|---|---|---|---|
| CT-50 | apenas comentários | sucesso; `Programa` sem filhos | Léxica + sintática | P `test_ct50` |
| CT-51 | `print(1)` (um único comando) | AST com 1 comando | Sintática | P `test_ct51` |
| CT-52 | 50 parênteses aninhados | AST válida | Sintática | P `test_ct52` |
| CT-53 | 150 parênteses aninhados | erro "Aninhamento excede o limite de 100 níveis" | Sintática (segurança) | P `test_ct53` |
| CT-54 | quebras de linha `\r\n` (Windows) | AST válida | Léxica + sintática | P `test_ct54` |
| CT-55 | campo vazio | HTTP 400 "O código não pode estar vazio." | Validação de entrada | A `test_codigo_vazio` |
| CT-56 | apenas espaços e tabulações | HTTP 400 | Validação de entrada | A `test_codigo_so_com_espacos` |
| CT-57 | mais de 5000 caracteres | HTTP 400 com mensagem de limite | Validação de entrada | A `test_codigo_acima_do_limite` |
| CT-58 | `codigo` não textual (`123`) | HTTP 400 | Validação de entrada | A `test_codigo_nao_texto` |
| CT-59 | corpo sem JSON | HTTP 400 | Validação de entrada | A `test_requisicao_sem_json` |

## 6. Testes da interface

Automatizados em `tests_interface/test_interface.py` (Playwright): árvore exibida para código válido; erro sintático
com posição e sem árvore; erro léxico distinto do sintático; entrada vazia e acima do limite; destaque de nó, regra e
trecho; expandir/recolher; mesmas quantidades de nós nas duas visões; filtro por tipo; exportação JSON; passo a passo
completo; posições da árvore contidas nas da tabela; todos os exemplos do menu; tela de 390 px sem rolagem horizontal.

Etapa 5:
- tabela de símbolos por escopo;
- erro semântico com regra, posição, sugestão e nó de origem;
- rótulos distintos para erro léxico, sintático e semântico;
- semântica não executada com erro sintático;
- clique no símbolo destaca a declaração, os usos e o nó;
- clique no erro semântico destaca o nó da AST e o trecho;
- posições da tabela de símbolos iguais às dos tokens;
- entrada grande (400 variáveis);
- tema escuro salvo após recarregar;
- arrastar a árvore gráfica (o arrasto não seleciona nó, e o clique simples continua selecionando);
- passo a passo sem rolar a página.

Modo desafio e montagem da árvore ([`modos-ativos.md`](modos-ativos.md)):
- resultado escondido até responder;
- correção, explicação e placar;
- resposta errada marcada;
- fluxo normal sem o modo;
- árvore de `1 + 2 * 3` montada corretamente com cliques;
- raiz errada e dica;
- os dois `-` de `10 - 3 - 2` distinguidos pela posição;
- arrastar peça e mostrar resposta (parênteses não viram peças);
- expressão não suportada ou inválida;
- expressão tirada do código analisado.

### Testes manuais (fluxo completo)

Fluxo: inserir código → solicitar análise → visualizar tokens → visualizar AST ou erros.

| ID | Ação | Resultado esperado | Status |
|---|---|---|---|
| CM-01 | Selecionar cada exemplo do menu e clicar em "Analisar" | resultado coerente com o grupo do exemplo (válido, erro léxico ou erro sintático) | Etapa 6 |
| CM-02 | Clicar em um nó da AST | o token correspondente fica destacado na tabela e o trecho é selecionado no editor | Etapa 6 |
| CM-03 | Clicar em "Linha X, coluna Y" de um erro | o editor seleciona a posição do erro | Etapa 6 |
| CM-04 | Alternar entre AST hierárquica e gráfica; expandir/recolher | as duas visões mostram a mesma árvore | Etapa 6 |
| CM-05 | Usar só o teclado (Tab, Enter, Ctrl+Enter, Esc+Tab para sair do editor) | todas as ações são possíveis sem mouse | Etapa 6 |
| CM-06 | Abrir em largura de 390 px (celular) | layout em uma coluna, sem rolagem horizontal da página | Etapa 6 |
| CM-07 | Botões A− / A+ | fonte muda entre 12 e 24 px | Etapa 6 |
| CM-08 | Digitar mais de 5000 caracteres | contador fica vermelho e a análise é bloqueada com aviso | Etapa 6 |
| CM-09 | Ambiente limpo: `git clone` + `docker compose up -d --build` | interface em `localhost:8080` e API em `localhost:5000` funcionando | Etapa 6 |

## Histórico de alterações

| Data | Alteração | Justificativa |
|---|---|---|
| 2026-11 | Versão inicial (Etapa 4) | — |
| 2026-11-30 | Seção 4 implementada e ampliada (CT-60 a CT-75); CT-14 e CT-15; testes de interface da Etapa 5 | Etapa 5: análise semântica. Os casos CT-60 a CT-64 mantiveram a entrada definida na Etapa 4; as mensagens passaram a citar o código da regra. CT-64 deixou de ser condicional porque a verificação de tipos entrou no escopo. |
