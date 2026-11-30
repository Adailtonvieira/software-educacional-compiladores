# Registro de Testes

Comando (com os contêineres rodando):

```bash
docker compose exec -e PYTHONPATH=/app backend pytest tests/ -v
```

## Execução de 30/11/2026 (2) — modo desafio e montagem da árvore (ambiente de desenvolvimento)

Os novos recursos de aprendizagem ativa foram testados no mesmo ambiente da execução anterior (backend e frontend
locais, sem Docker).

| Verificação | Comando | Resultado |
|---|---|---|
| Gerador de desafios (novo) | `PYTHONPATH=backend pytest backend/tests/test_desafios.py` | 17 aprovados |
| **Backend completo** | `PYTHONPATH=backend pytest backend/tests` | **286 aprovados, 0 falhas** |
| **Interface (Playwright)** | `pytest tests_interface` | **38 aprovados** (10 novos) |

Falhas encontradas e corrigidas durante o desenvolvimento:

- A explicação da raiz classificava `(1 + 2) * 3` como caso de associatividade. A lógica foi refeita para
  diferenciar precedência, parênteses e associatividade, e o teste `test_raiz_da_expressao_igual_a_ast` cobre os 5
  casos.
- A explicação repetia a posição do erro ("linha 3, coluna 10: Erro semântico na linha 3, coluna 10: ..."). O prefixo
  repetido foi removido.

As rotas `/api/analisar` e `/api/desafios` passaram a usar a mesma validação de entrada. Os testes de validação das
Etapas 2 a 5 continuaram passando sem nenhuma alteração.

## Execução de 30/11/2026 — Etapa 5 prática: análise semântica (ambiente de desenvolvimento)

Branch `etapa-5`. O backend Flask e o frontend foram servidos localmente, sem Docker e com o Ollama desligado. Ambiente:
Python 3.13 com pytest 8 e Playwright com Chromium. O módulo novo também foi compilado e executado com Python 3.11, a
versão do contêiner.

| Verificação | Comando | Resultado |
|---|---|---|
| Scanner (regressão da Etapa 3) | `PYTHONPATH=backend pytest backend/tests/test_scanner.py` | 82 aprovados |
| Parser (regressão da Etapa 4) | `... backend/tests/test_parser.py` | 59 aprovados |
| Analisador semântico (novo) | `... backend/tests/test_semantico.py` | 66 aprovados |
| API da Etapa 4 (regressão) | `... backend/tests/test_api_etapa4.py` | 15 aprovados |
| API da Etapa 5 (novo) | `... backend/tests/test_api_etapa5.py` | 10 aprovados |
| Integração com a IA (Ollama simulado) | `... backend/tests/test_ia.py` | 37 aprovados (3 novos) |
| **Backend completo** | `PYTHONPATH=backend pytest backend/tests` | **269 aprovados, 0 falhas** |
| Interface (Playwright) | `pytest tests_interface` | **28 aprovados** (11 novos) |
| Testes funcionais por grupo | `PYTHONPATH=backend python avaliacao/testes_funcionais.py` | **55 de 55** (15 válidos, 4 léxicos, 13 sintáticos, 13 semânticos, 5 de validação, 5 de borda) |
| Scripts da avaliação (dados sintéticos) | `pytest avaliacao/tests` | 9 aprovados |

**Falhas encontradas e correções:**

1. **Regressão nos nós da AST.** A primeira versão acrescentava o campo `nome_pos` ao nó `Funcao`, e o teste da
   Etapa 4 `test_todo_no_tem_campos_documentados` falhou. A correção foi **reverter** a mudança na AST: o analisador
   passou a receber os tokens e a localizar o nome da função pelo identificador logo após o `def`. O teste da Etapa 4
   não foi alterado.
2. **Valor de `etapas.semantica`.** `test_campos_novos_ast_e_etapas` (API da Etapa 4) e
   `test_ct42_parser_nao_executa_com_erro_lexico` (parser) esperavam `"nao_implementada"`. Essa mudança é intencional,
   porque a etapa agora existe. As expectativas foram atualizadas para `"ok"` e `"nao_executada"`, com comentário no
   código. Nenhuma outra expectativa das Etapas 3 e 4 mudou.
3. **Exemplos da interface.** `test_todos_os_exemplos_analisam_sem_quebrar` falhou no grupo novo "Erros semânticos",
   que não tem erro sintático. O teste passou a verificar também o resultado esperado da semântica em cada grupo.
4. **Teste de arrasto.** O primeiro teste de arrastar a árvore falhou porque o quadro estava fora da área visível da
   página. O próprio teste foi corrigido, rolando até o quadro antes de arrastar.

**Verificação dos pedidos de interface:**

- **Tema escuro:** alterna, fica salvo após recarregar e muda o fundo para `rgb(21, 23, 28)`.
- **Arrastar a árvore:** um arrasto de 80 × 50 px desloca a árvore exatamente 80 × 50 px. O arrasto não seleciona nó,
  e o clique simples continua selecionando.
- **Passo a passo:** em 5 cliques seguidos em *Próximo*, a posição de rolagem da página não mudou, e o foco continuou
  no botão. Antes, o foco ia para o editor e a página subia até o topo.

**Pendente:**

- Repetir no Docker: `docker compose up -d --build` e
  `docker compose exec -e PYTHONPATH=/app backend pytest tests/ -v` (esperado: 269 aprovados).
- Validar o fluxo completo em `localhost:8080`, incluindo a tabela de símbolos e os erros semânticos.

## Execução de 29/11/2026 — Etapa 5 (ambiente de desenvolvimento)

Versão: `main` no commit `5dd4cf4`, mais os scripts de avaliação da branch `etapa-5`. Backend Flask e frontend servidos
localmente, sem Docker e com o Ollama desligado. Ambiente: Python 3.11 ou superior, pytest 8 e Playwright com Chromium.

| Verificação | Comando | Resultado |
|---|---|---|
| Suíte do backend (scanner, parser, API, IA) | `PYTHONPATH=backend pytest backend/tests` | 190 aprovados, 0 falhas |
| Interface (Playwright) | `pytest tests_interface` | 17 aprovados, 0 falhas |
| Testes funcionais por grupo (CT-01 a CT-59) | `PYTHONPATH=backend python avaliacao/testes_funcionais.py` | 39 de 39 aprovados (13 válidos, 4 léxicos, 12 sintáticos, 5 de validação, 5 de borda) |
| Script de análise do formulário (dados sintéticos) | `pytest avaliacao/tests` | 9 aprovados |

A resposta esperada da questão objetiva O1 do formulário foi conferida na ferramenta: em `x = 1 + 2 * 3`, a soma é a raiz da expressão.

## Execução de 23/11/2026 — ambiente Docker real, pelo navegador

Aplicação rodando no computador do aluno com `docker compose` (frontend nginx em `localhost:8080`, backend Flask em
`localhost:5000`, Ollama com `llama3.2` instalado, sem GPU). Testes executados no Chrome, na interface e na API reais,
com a versão da `main` que contém zoom, passo a passo, código classificado e assistente de IA.

### Fluxo completo com todos os exemplos da interface (18)

| Exemplo | Léxica | Sintática | Tokens | Nós da AST | Erro (posição) | Status |
|---|---|---|---|---|---|---|
| Atribuição simples | ok | ok | 3 | 4 | — | aprovado |
| Precedência: 10 + 5 * 2 | ok | ok | 7 | 8 | — | aprovado |
| Associatividade: 20 - 5 - 3 | ok | ok | 7 | 8 | — | aprovado |
| Parênteses: (10 + 5) * 2 | ok | ok | 9 | 8 | — | aprovado |
| Precedência e parênteses | ok | ok | 22 | 21 | — | aprovado |
| Condicional if/else | ok | ok | 18 | 14 | — | aprovado |
| Repetição while | ok | ok | 17 | 16 | — | aprovado |
| Função com return | ok | ok | 24 | 17 | — | aprovado |
| Programa combinado | ok | ok | 49 | 41 | — | aprovado |
| Caractere não reconhecido | erro | não executada | 2 | — | 1:5 | aprovado |
| Número malformado | erro | não executada | 2 | — | 1:9 | aprovado |
| Erro léxico + código válido | erro | não executada | 7 | — | 1:7 | aprovado |
| Falta ':' no if | ok | erro | 7 | — | 1:9 | aprovado |
| Parêntese não fechado | ok | erro | 7 | — | 1:14 | aprovado |
| Operadores consecutivos | ok | erro | 6 | — | 1:9 | aprovado |
| else sem if | ok | erro | 5 | — | 1:1 | aprovado |
| Indentação inesperada | ok | erro | — | — | 2:1 ("aumento de indentação") | aprovado |
| Bloco ausente (fim inesperado) | ok | erro | — | — | 1:14 ("terminou antes de concluir o while iniciado na linha 1") | aprovado |

Em todos os válidos a mensagem informou que o parser consumiu todos os tokens (por exemplo, "7 de 7").

### Interface

| Verificação | Resultado observado | Status |
|---|---|---|
| AST de `resultado = 10 + 5 * 2` | Programa › Atribuicao(=) › Identificador(resultado) › OperacaoBinaria(+) › LiteralInteiro(10) › OperacaoBinaria(*) › LiteralInteiro(5) › LiteralInteiro(2): `*` abaixo de `+` | aprovado |
| Clique no nó `*` | editor seleciona `5 * 2`; tabela destaca o token `*` (linha 1, coluna 20); painel mostra a regra `termo = fator { ( "*" \| "/" ) fator }` e o trecho 1:18–1:22 | aprovado |
| Posições dos nós × tabela de tokens | os 7 nós (exceto Programa) têm posição presente na tabela | aprovado |
| Recolher / expandir tudo | todos os nós fechados / todos abertos | aprovado |
| Filtro por tipo (LiteralInteiro) | 3 destacados, 5 esmaecidos | aprovado |
| Passo a passo | 8 passos; o último conclui `Programa`; nenhum nó oculto ao final | aprovado |
| Visão gráfica e zoom | 8 nós; "ajustar à tela" 552 px num quadro de 556 px; 100% → 596 px; − → 477 px; + + → 745 px | aprovado |
| Campo vazio | aviso "Digite um código ou escolha um exemplo antes de analisar." | aprovado |
| 5400 caracteres | contador vermelho "5400 / 5000" e aviso de limite; análise não enviada | aprovado |

### API (backend no contêiner)

| Verificação | Resultado observado | Status |
|---|---|---|
| Código válido | HTTP 200; campos `ast, erros, etapas, lexico, sintatico, sucesso, tokens` | aprovado |
| Erro sintático | HTTP 200; `ast` nula; `ERRO_SINTATICO` 1:9, regra `se` | aprovado |
| Dois erros léxicos (`a = @` / `b = $`) | 2 erros (1:5 e 2:5), 7 tokens, parser não executado | aprovado |
| Vazio / só espaços / 5001 caracteres / não texto / sem JSON | HTTP 400 nos cinco casos, com mensagem | aprovado |
| Só comentário | HTTP 200, sucesso, `Programa` sem filhos | aprovado |
| 50 / 150 níveis de parênteses | 50: sucesso; 150: "Aninhamento excede o limite de 100 níveis." | aprovado |
| Quebras de linha `\r\n` | sucesso | aprovado |
| `GET /api/gramatica` | símbolo inicial `programa`, 17 não terminais | aprovado |

### Assistente de IA (Llama 3.2 real, sem GPU)

| Verificação | Tempo | Resultado | Status |
|---|---|---|---|
| `GET /api/ia/status` | — | disponível, `llama3.2` instalado | aprovado |
| Explicar o nó `*` | 51 s (1ª resposta, com carregamento) | citou posição, pai, filhos e a regra `termo` corretamente; chamou o próprio nó de "fator" (erro conceitual) | aprovado com ressalva |
| Entender o erro de `if x > 0` | 33 s | explicou a falta de `:` e a correção; disse que o bloco do if fica "entre chaves {}" (erro conceitual) | aprovado com ressalva |
| Explicar o token `if` | 36 s | explicou palavra reservada e a função do `if` | aprovado |
| Professor virtual: "Qual a diferença entre AST e árvore de derivação?" | 49 s | resposta conceitual genérica; traduziu AST como "Árvore de Estrutura" | aprovado com ressalva |

O tempo esgotado observado antes (limite de 180 s sem streaming) não ocorreu após a mudança para streaming e
contexto enxuto. As ressalvas confirmam que a IA pode errar conceitos e que o resultado oficial é o do compilador.

### Pendente

- Rodar a suíte automatizada dentro do contêiner e anotar aqui o total:
  `docker compose exec -e PYTHONPATH=/app backend pytest tests/ -v` (esperado: 190 aprovados).
- Testar a interface em tela de celular no navegador real (no ambiente de desenvolvimento passou em 390 px).
- Persistência do volume do Ollama após `docker compose down` e `up` (o modelo não deve precisar de novo `pull`).

## Execução de 18/11/2026 (3) — branch `ollama` (assistente de IA)

| Arquivo | Testes | Resultado |
|---|---|---|
| `backend/tests/test_scanner.py` | 82 | aprovados |
| `backend/tests/test_parser.py` | 59 | aprovados |
| `backend/tests/test_api_etapa4.py` | 15 | aprovados |
| `backend/tests/test_ia.py` | 26 | aprovados (Ollama simulado) |
| `tests_interface/test_interface.py` | 16 | aprovados com um Ollama simulado no ar; os testes de IA e de análise também passaram com o Ollama desligado |

**Pendente:** teste com o Llama 3.2 real no Docker (instalação do modelo, explicação de nó e de erro, tempo de
resposta, volume persistente após `docker compose down` e `up`).

## Execução de 18/11/2026 (2) — requisitos completos da Etapa 4

| Arquivo | Testes | Resultado |
|---|---|---|
| `backend/tests/test_scanner.py` | 82 | 82 aprovados |
| `backend/tests/test_parser.py` | 59 | 59 aprovados |
| `backend/tests/test_api_etapa4.py` | 15 | 15 aprovados |
| `tests_interface/test_interface.py` | 13 | 13 aprovados |
| **Total** | **169** | **169 aprovados, 0 falhas** |

- Backend: Python 3.13 e pytest 8, fora do Docker. Interface: Playwright com Chrome, com o backend Flask e o frontend
  servidos localmente (sem nginx).
- Novos testes do parser: exemplos do enunciado (`10 + 5 * 2`, `20 - 5 - 3`, `(10 + 5) * 2`), regra gramatical de
  cada nó, posições inicial e final, consumo de todos os tokens pelo parser, posições dos nós iguais às da tabela,
  mensagens que citam a construção aberta, regra violada no erro e ausência de detalhes internos nas mensagens.
- Novos testes de endpoint: blocos `lexico` e `sintatico` da resposta e rota `GET /api/gramatica`.
- Defeito encontrado e corrigido: com o registro da regra em análise, cada nível de aninhamento passou a usar mais
  quadros de pilha e o caso de 150 parênteses estourava a recursão do Python antes do limite de 100 níveis. Corrigido
  elevando o limite de recursão no parser e tratando `RecursionError` com mensagem didática (caso CT-53).

**Pendente:** repetir no ambiente Docker (`docker compose up -d --build` e
`docker compose exec -e PYTHONPATH=/app backend pytest tests/ -v`) e validar o fluxo completo pela interface em
`http://localhost:8080`, registrando o resultado aqui.

## Execução de 18/11/2026 (1) — revisão da Etapa 3 e Etapa 4

| Arquivo | Testes | Resultado |
|---|---|---|
| `tests/test_scanner.py` | 82 | 82 aprovados |
| `tests/test_parser.py` | 34 | 34 aprovados |
| `tests/test_api_etapa4.py` | 11 | 11 aprovados |
| **Total** | **127** | **127 aprovados, 0 falhas** |

- Ambiente desta execução: Python 3.13 e pytest 8, fora do Docker. Repetir no contêiner (Python 3.11) com o comando
  acima e anotar o resultado aqui.
- Os números contam cada combinação dos testes parametrizados (por exemplo, um teste por palavra reservada).

### O que a suíte do scanner verifica

- Campos do token (`tipo`, `lexema`, `linha`, `coluna`) e do erro (`tipo`, `lexema`, `linha`, `coluna`, `mensagem`).
- Cada palavra reservada, e que prefixos como `iffy` e `true` são identificadores.
- Identificadores com `_` e dígitos.
- Literais inteiros, reais e de texto (aspas simples, duplas, vazias e com `#` dentro).
- Operadores de dois caracteres como um único token, inclusive sem espaços (`a<=b`).
- Cada delimitador.
- Comentários ignorados, inclusive com símbolos inválidos dentro; tabulação e `\r\n` como espaço.
- Linha e coluna em uma e em várias linhas, com linhas em branco e após comentário.
- Posição exata do erro; acúmulo de vários erros sem interromper a análise; tokens válidos reconhecidos depois de um
  erro; 13 símbolos fora do escopo.
- Número malformado (`12abc`) e string não fechada, cada um como um único erro.
- Caractere Unicode fora do escopo (`π`).
- Contagem por categoria de um programa completo e código vazio.

### Correções feitas nesta revisão

- Removido `backend/test_api.py`, teste da Etapa 2 que esperava o campo `mensagem` (retirado da API na Etapa 3) e
  falharia se executado. Os casos dele (código vazio, só espaços, sem JSON) estão em `tests/test_api_etapa4.py`.
- Suíte do scanner ampliada de 3 para 82 testes.

### Testes de regressão (Etapas 1 a 3)

- Os três testes originais do scanner foram mantidos sem alteração no início de `tests/test_scanner.py`.
- O formato da resposta da Etapa 3 (`sucesso`, `tokens`, `erros`) é verificado em `test_contrato_etapa3_preservado` e
  `test_erro_lexico_mantem_formato_da_etapa3`.
- A interface foi verificada no Chrome com todos os exemplos do menu.

## Etapa 3 (registro original)

- Resultado: 4 testes aprovados (tokens básicos, palavras reservadas, erro léxico, requisição vazia).
- Regressão: o ambiente Docker subiu; a comunicação frontend-backend funcionou; a interface não quebrou com entradas
  inválidas.
