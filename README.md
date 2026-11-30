# Software educacional de compiladores

Ferramenta web para apoiar o ensino de **compiladores**. O estudante escreve (ou escolhe) um programa em um
**subconjunto de Python** e acompanha as etapas da compilação: os **tokens** reconhecidos pela análise léxica, a
**árvore sintática abstrata (AST)** montada pela análise sintática, a **tabela de símbolos** construída pela análise
semântica e os **erros** de cada etapa (léxicos, sintáticos e semânticos), com linha, coluna, regra violada e sugestão
de correção.

| Etapa | Situação | Conteúdo |
|---|---|---|
| 1 | ✅ | Estrutura de pastas, Docker Compose, "Hello, World!" |
| 2 | ✅ | Comunicação frontend ↔ backend e validação de entrada |
| 3 | ✅ | **Análise léxica** (scanner), tabela de tokens, erros léxicos |
| 4 | ✅ | **Análise sintática** (parser), AST, erros sintáticos |
| 5 | ✅ | **Análise semântica**, tabela de símbolos, erros semânticos com explicação da regra violada |

---

## Sumário

1. [Linguagem foco e justificativa](#1-linguagem-foco-e-justificativa)
2. [Estrutura do projeto](#2-estrutura-do-projeto)
3. [Como executar](#3-como-executar)
4. [Como executar os testes](#4-como-executar-os-testes)
5. [Escopo léxico](#5-escopo-léxico-análise-léxica)
6. [Escopo sintático e gramática](#6-escopo-sintático-e-gramática-análise-sintática)
7. [Contrato de comunicação (API)](#7-contrato-de-comunicação-api)
8. [Interface](#8-interface)
9. [Decisões de projeto](#9-decisões-de-projeto)
10. [Limitações conhecidas](#10-limitações-conhecidas)
11. [Documentação complementar](#11-documentação-complementar)
12. [Assistente de IA com Ollama (diferencial opcional)](#12-assistente-de-ia-com-ollama-diferencial-opcional)
13. [Análise semântica e tabela de símbolos (Etapa 5)](#13-análise-semântica-e-tabela-de-símbolos-etapa-5)
14. [Aprendizagem ativa: modo desafio e montagem da árvore](#14-aprendizagem-ativa-modo-desafio-e-montagem-da-árvore)

---

## 1. Linguagem foco e justificativa

**Python 3 (subconjunto).** A escolha se apoia em três razões:

1. **Simplicidade sintática:** o estudante concentra a atenção nos conceitos de compilação, e não na complexidade da
   linguagem analisada.
2. **Familiaridade do público-alvo:** Python é a linguagem introdutória mais usada nos cursos de Computação, então as
   construções analisadas já são conhecidas.
3. **Indentação significativa:** blocos definidos por recuo geram exemplos léxicos e sintáticos interessantes, pouco
   comuns nas linguagens didáticas inventadas.

Não se pretende analisar Python inteiro: apenas as construções listadas nas seções 5 e 6.

---

## 2. Estrutura do projeto

```
software-educacional-compiladores/
├── compose.yaml                 # orquestra os contêineres frontend e backend
├── README.md
├── backend/                     # Python 3.11 + Flask (porta 5000)
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── app.py                   # rotas da API: validação, orquestração e logs
│   ├── ia.py                    # assistente opcional (Ollama + Llama 3.2)
│   ├── desafios.py              # perguntas do modo desafio, geradas da análise real
│   ├── analisador/
│   │   ├── __init__.py
│   │   ├── lexico.py            # scanner + tokens estruturais de indentação
│   │   ├── sintatico.py         # parser descendente recursivo + AST
│   │   └── semantico.py         # análise semântica + tabela de símbolos (Etapa 5)
│   └── tests/
│       ├── test_scanner.py      # testes do scanner (análise léxica)
│       ├── test_parser.py       # testes do parser (casos CT-xx)
│       ├── test_semantico.py    # testes do analisador semântico (cada regra, + e −)
│       ├── test_api_etapa4.py   # testes do endpoint e da validação de entrada
│       ├── test_api_etapa5.py   # testes do bloco "semantico" do endpoint
│       ├── test_desafios.py     # testes do gerador de perguntas do modo desafio
│       └── test_ia.py           # testes da integração com o Ollama (simulado)
├── avaliacao/                   # formulário, análise das respostas e testes funcionais (Etapa 5)
├── tests_interface/
│   └── test_interface.py        # testes da interface no navegador (Playwright)
├── frontend/                    # HTML/CSS/JS puro servido por nginx (porta 8080)
│   ├── Dockerfile
│   ├── nginx.conf
│   └── index.html
└── docs/
    ├── gramatica.md             # gramática, estratégia do parser e estrutura da AST
    ├── semantica.md             # escopo semântico, regras, tabela de símbolos, contrato
    ├── modos-ativos.md          # modo desafio e montagem da árvore
    ├── protocolo-avaliacao.md   # protocolo da avaliação por pares
    ├── casos-de-teste.md        # casos de teste planejados (válidos, inválidos, borda)
    ├── registro_testes.md       # registro das execuções dos testes
    ├── fluxograma.md            # fluxograma e arquitetura (+ .png, .pdf, .dot)
    └── ...
```

---

## 3. Como executar

### Pré-requisitos

| Ferramenta | Versão mínima | Como verificar |
|---|---|---|
| Git | 2.30+ | `git --version` |
| Docker Desktop | 24+ | `docker --version` |
| Docker Compose | v2+ | `docker compose version` |

**Windows:** o Docker Desktop precisa do **WSL 2** com uma distribuição Linux. Para instalar, no PowerShell como
administrador:

```powershell
wsl --install -d Ubuntu
```

### Passo a passo

```bash
git clone https://github.com/Adailtonvieira/software-educacional-compiladores.git
cd software-educacional-compiladores
docker compose up -d --build
```

- Interface: <http://localhost:8080>
- API: <http://localhost:5000/api/analisar>

Para encerrar:

```bash
docker compose down
```

Depois de atualizar o código (`git pull`), rode `docker compose up -d --build` de novo e recarregue a página com
**Ctrl+F5**.

---

## 4. Como executar os testes

Com os contêineres rodando:

```bash
docker compose exec -e PYTHONPATH=/app backend pytest tests/ -v
```

| Arquivo | O que testa |
|---|---|
| `tests/test_scanner.py` | Cada categoria léxica, prefixos de palavras reservadas, operadores de dois caracteres, comentários, linha e coluna, acúmulo de vários erros, número malformado, string não fechada, programa completo |
| `tests/test_parser.py` | Estrutura da AST (precedência, associatividade, blocos), erros sintáticos e casos de borda |
| `tests/test_api_etapa4.py` | Formato da resposta (`lexico`, `sintatico`), compatibilidade com a Etapa 3, rota `/api/gramatica`, validação de entrada (vazio, limite, não texto, sem JSON) |
| `tests/test_semantico.py` | Cada regra semântica com caso positivo e negativo, escopos e sombreamento, tipos, ausência de cascata, atributos e posições da tabela de símbolos |
| `tests/test_api_etapa5.py` | Bloco `semantico` da resposta, tabela parcial, semântica não executada com erro léxico/sintático, campos das Etapas 3 e 4 preservados |
| `tests/test_ia.py` | Integração com o Ollama (simulado), inclusive explicação de erro semântico e de símbolo |
| `tests/test_desafios.py` | Perguntas do modo desafio: respostas iguais às do compilador (fase, raiz, linha, regra, escopo, tipo, tokens), determinismo e rota |
| `tests_interface/test_interface.py` | Interface no navegador: árvore exibida, erros léxico × sintático × semântico, tabela de símbolos por escopo, destaque de nó, símbolo e erro, expandir/recolher, filtro, exportação, passo a passo (sem rolar a página), arrastar a árvore, tema escuro, consistência entre tabelas e árvore, todos os exemplos, tela de celular |

**Testes da interface** (rodam fora do Docker, com a aplicação no ar):

```bash
pip install pytest playwright
playwright install chromium
pytest tests_interface -v
```

**Relatório dos testes funcionais por grupo** (entradas válidas e inválidas, esperado × observado):

```bash
PYTHONPATH=backend python avaliacao/testes_funcionais.py   # gera avaliacao/resultados/testes_funcionais.md
```

Os casos estão documentados em [`docs/casos-de-teste.md`](docs/casos-de-teste.md) e as execuções em
[`docs/registro_testes.md`](docs/registro_testes.md).

---

## 5. Escopo léxico (análise léxica)

O scanner (`backend/analisador/lexico.py`) percorre o código com **uma expressão regular mestre** formada por grupos
nomeados. As categorias são testadas **na ordem da tabela**, e vence a primeira que casa na posição atual. Espaços e
comentários são consumidos, mas não viram tokens.

| Ordem | Categoria (`tipo`) | Padrão | Exemplos válidos | Observações |
|---|---|---|---|---|
| 1 | `PALAVRA_RESERVADA` | `if else while for def return True False` (palavra inteira) | `if`, `True` | `iffy` e `true` são identificadores |
| 2 | *erro:* número malformado | dígitos seguidos de letra ou `_` | — | `12abc` gera **um** erro léxico |
| 3 | `IDENTIFICADOR` | letra ou `_`, seguida de letras, dígitos ou `_` | `x`, `_total`, `contador1` | — |
| 4 | `LITERAL_REAL` | dígitos `.` dígitos | `3.14`, `0.5` | testado antes do inteiro |
| 5 | `LITERAL_INTEIRO` | dígitos | `0`, `42` | — |
| 6 | `LITERAL_STRING` | texto entre `"` ou `'` na mesma linha | `"ok"`, `'a'`, `""` | `#` dentro de string não é comentário |
| 7 | *erro:* string não fechada | aspa sem fechamento até o fim da linha | — | gera um erro léxico |
| 8 | `OPERADOR` | `==` `!=` `<=` `>=` `+` `-` `*` `/` `=` `<` `>` | `>=` | os de dois caracteres formam **um** token |
| 9 | `DELIMITADOR` | `(` `)` `[` `]` `:` `,` | `:` | — |
| 10 | *(ignorado)* comentário | `#` até o fim da linha | `# nota` | não gera token |
| 11 | *(ignorado)* espaço | espaço, tabulação, `\r`, `\n` | — | só atualiza linha e coluna |
| 12 | *erro:* caractere não reconhecido | qualquer outro caractere | — | `@ $ ? ! & ; { } % π`... |

**Linha e coluna** começam em 1. A coluna conta caracteres (uma tabulação conta como 1).

**Erros léxicos.** O scanner **não para** no primeiro erro: registra o erro, avança e continua reconhecendo os tokens
seguintes, para que o estudante veja todos os problemas de uma vez. Mensagens possíveis:

| Situação | Mensagem |
|---|---|
| Caractere fora do alfabeto | `Caractere não reconhecido: '@'` |
| Número seguido de letra | `Literal numérico malformado: '12abc' (um nome não pode começar com dígito)` |
| Aspa sem fechamento na linha | `String não fechada: "abc (faltou a aspa final na mesma linha)` |

---

## 6. Escopo sintático e gramática (análise sintática)

A documentação completa (símbolo inicial, terminais × tokens, precedência, exemplos válidos e inválidos, estratégia
do parser, formato da AST e diferença entre AST e árvore de derivação) está em
[`docs/gramatica.md`](docs/gramatica.md). Resumo:

| Suportado | Não suportado nesta versão |
|---|---|
| Atribuição simples (`x = expr`) | `for`, `elif`, `and`/`or`/`not`, `in` |
| Expressões `+ - * /`, menos unário, parênteses | listas, tuplas, dicionários, índices `a[i]` |
| Comparações `== != < > <= >=` (uma por expressão) | comparações encadeadas (`a < b < c`) |
| `if` / `else`, `while`, blocos aninhados por indentação | classes, `import`, `try`, `lambda`, decoradores |
| `def nome(params):` e `return [expr]` | atribuição múltipla ou aumentada (`a, b = ...`, `+=`) |
| Chamadas de função (`print(x)`, `soma(1, 2)`) | comando na mesma linha do `:` (`if x: y = 1`) |
| Inteiros, reais, textos, `True`, `False`, comentários | quebra de linha dentro de parênteses; mistura de tab e espaço |

```ebnf
programa        = { comando } FIM_DE_ARQUIVO ;
comando         = comando_simples NOVA_LINHA | se | enquanto | funcao ;
comando_simples = retorno | atribuicao | expressao ;
atribuicao      = IDENTIFICADOR "=" expressao ;
retorno         = "return" [ expressao ] ;
se              = "if" expressao ":" bloco [ "else" ":" bloco ] ;
enquanto        = "while" expressao ":" bloco ;
funcao          = "def" IDENTIFICADOR "(" [ parametros ] ")" ":" bloco ;
parametros      = IDENTIFICADOR { "," IDENTIFICADOR } ;
bloco           = NOVA_LINHA INDENTACAO comando { comando } DEDENTACAO ;
expressao       = aritmetica [ op_relacional aritmetica ] ;
op_relacional   = "==" | "!=" | "<" | ">" | "<=" | ">=" ;
aritmetica      = termo { ( "+" | "-" ) termo } ;
termo           = fator { ( "*" | "/" ) fator } ;
fator           = ( "+" | "-" ) fator | atomo ;
atomo           = IDENTIFICADOR [ "(" [ argumentos ] ")" ]
                | LITERAL_INTEIRO | LITERAL_REAL | LITERAL_STRING
                | "True" | "False" | "(" expressao ")" ;
argumentos      = expressao { "," expressao } ;
```

**Precedência** (da menor para a maior): comparação (não associativa) < `+ -` (à esquerda) < `* /` (à esquerda) <
unário. Assim, `10 + 5 * 2` é `10 + (5 * 2)`, `20 - 5 - 3` é `(20 - 5) - 3` e `(10 + 5) * 2` multiplica a soma.

`NOVA_LINHA`, `INDENTACAO`, `DEDENTACAO` e `FIM_DE_ARQUIVO` são **tokens estruturais**, gerados a partir das linhas e
do recuo do código, como no Python. O parser os usa, mas eles **não aparecem** na lista `tokens` da resposta.

Tipos de nó da AST: `Programa`, `Atribuicao`, `Identificador`, `Se`, `Enquanto`, `Funcao`, `Parametros`, `Parametro`,
`Bloco` (valor `então`, `senão` ou `corpo`), `Retorno`, `Chamada`, `OperacaoBinaria`, `OperacaoRelacional`,
`OperacaoUnaria`, `LiteralInteiro`, `LiteralReal`, `LiteralTexto`, `LiteralLogico`.

---

## 7. Contrato de comunicação (API)

### Requisição

`POST /api/analisar` com `Content-Type: application/json`:

```json
{ "codigo": "x = 10" }
```

| Campo | Tipo | Regras |
|---|---|---|
| `codigo` | texto | obrigatório; não pode ser vazio nem só espaços; até 5000 caracteres |

### Respostas

| HTTP | Quando | Corpo |
|---|---|---|
| 200 | Entrada válida (mesmo que o código tenha erros léxicos, sintáticos ou semânticos) | objeto de análise (abaixo) |
| 400 | Corpo não é JSON, `codigo` ausente ou não textual, vazio, só espaços ou acima de 5000 caracteres | `{"erro": "<mensagem>"}` |
| 500 | Falha inesperada no servidor (nenhum detalhe interno é exposto) | `{"erro": "Erro interno ao analisar o código..."}` |

**Objeto de análise:**

| Campo | Tipo | Descrição |
|---|---|---|
| `sucesso` | booleano | `true` se não houve erro léxico nem sintático (significado da Etapa 3, preservado) |
| `tokens` | lista de Token | tokens na ordem do código (também quando há erros léxicos) |
| `erros` | lista de Erro | erros léxicos (todos) e, se o parser rodou, o primeiro erro sintático |
| `ast` | No ou `null` | árvore sintática; `null` se houve erro ou o parser não rodou |
| `etapas` | objeto | `lexica`: `ok`/`erro`; `sintatica` e `semantica`: `ok`/`erro`/`nao_executada` |
| `lexico` | objeto | `sucesso`, `tokens`, `erros` (só os léxicos) |
| `sintatico` | objeto | `executado`, `sucesso`, `ast`, `erros` (só os sintáticos), `tokens_consumidos` (quantos tokens o parser consumiu) e `motivo` (por que não foi executado, ou `null`) |
| `semantico` | objeto | **Etapa 5:** `executado`, `sucesso`, `tabelaSimbolos`, `escopos`, `erros`, `avisos` e `motivo` (detalhes em [`docs/semantica.md`](docs/semantica.md#4-contrato-de-comunicação)) |
| `sucesso_total` | booleano | **Etapa 5:** `true` se as três análises terminaram sem erros |

**Token:** `tipo` (categoria da seção 5), `lexema` (texto original), `linha`, `coluna` (inteiros a partir de 1).

**Erro léxico:** `tipo` = `"ERRO_LEXICO"`, `lexema`, `linha`, `coluna`, `mensagem`.

**Erro sintático:** `tipo` = `"ERRO_SINTATICO"`, `lexema`, `linha`, `coluna`, `mensagem`, `esperado`, `encontrado`,
`dica` (texto ou `null`), `regra` (não terminal em análise), `producao` (texto da regra) e `abertura`
(`{linha, coluna}` da construção que ficou aberta, ou `null`).

**No (AST):** `tipo`, `valor` (texto ou `null`), `regra` (não terminal que reconheceu o nó), `linha` e `coluna` (token
que identifica o nó), `inicio` e `fim` (`{linha, coluna}` do trecho completo) e `filhos` (lista de No). Tipos de nó e
exemplos em [`docs/gramatica.md`](docs/gramatica.md#8-estrutura-da-ast).

**Erro semântico:** `tipo` = `"ERRO_SEMANTICO"` (ou `"AVISO_SEMANTICO"`), `gravidade`, `regra` (código, ex.:
`IDENTIFICADOR_NAO_DEFINIDO`), `titulo`, `lexema`, `linha`, `coluna`, `inicio`, `fim`, `mensagem`, `explicacao` (regra da
linguagem), `dica` (sugestão de correção), `escopo` e `no` (nó da AST de origem).

**Símbolo:** `nome`, `categoria` (`variavel`/`parametro`/`funcao`), `tipo`, `escopo`, `linha`, `coluna`,
`inicializado`, `usado`, `usos`, `atribuicoes`, `sombreia`, `no` e, para funções, `parametros`, `aridade` e
`tipo_retorno`.

**Modo desafio:** `POST /api/desafios` (mesmo corpo e mesmas validações de `/api/analisar`) devolve
`{"desafios": [{id, tipo, enunciado, opcoes, resposta, explicacao, foco}], "analise": <objeto de análise>}`.

**Regras semânticas:** `GET /api/semantica/regras` devolve o catálogo de regras e as funções embutidas aceitas.

**Gramática:** `GET /api/gramatica` devolve `simbolo_inicial`, `producoes`, `nao_terminais`, `terminais` (com a
categoria de token correspondente) e `categorias_lexicas`.

### Exemplos

Sucesso:

```json
{
  "sucesso": true,
  "tokens": [
    { "tipo": "IDENTIFICADOR", "lexema": "x", "linha": 1, "coluna": 1 },
    { "tipo": "OPERADOR", "lexema": "=", "linha": 1, "coluna": 3 },
    { "tipo": "LITERAL_INTEIRO", "lexema": "10", "linha": 1, "coluna": 5 }
  ],
  "erros": [],
  "ast": {
    "tipo": "Programa", "valor": null, "linha": 1, "coluna": 1,
    "filhos": [{
      "tipo": "Atribuicao", "valor": "=", "linha": 1, "coluna": 1,
      "filhos": [
        { "tipo": "Identificador", "valor": "x", "linha": 1, "coluna": 1, "filhos": [] },
        { "tipo": "LiteralInteiro", "valor": "10", "linha": 1, "coluna": 5, "filhos": [] }
      ]
    }]
  },
  "etapas": { "lexica": "ok", "sintatica": "ok", "semantica": "ok" },
  "semantico": {
    "executado": true, "sucesso": true,
    "tabelaSimbolos": [
      { "nome": "x", "categoria": "variavel", "tipo": "int", "escopo": "global", "linha": 1, "coluna": 1,
        "inicializado": true, "usado": false }
    ],
    "erros": [], "avisos": []
  },
  "sucesso_total": true
}
```

Erro semântico (`x = 10` / `total = x + y`): `sucesso` continua `true` (léxico e sintático ok) e o erro vem em
`semantico.erros`:

```json
{
  "tipo": "ERRO_SEMANTICO", "gravidade": "erro", "regra": "IDENTIFICADOR_NAO_DEFINIDO", "titulo": "Nome não definido",
  "lexema": "y", "linha": 2, "coluna": 13,
  "mensagem": "Erro semântico na linha 2, coluna 13: o nome 'y' foi usado, mas não recebeu valor neste escopo nem em escopos externos.",
  "explicacao": "Em Python, uma variável só existe depois de receber um valor com '='. ...",
  "dica": "Atribua um valor antes de usá-lo, por exemplo 'y = 0'.",
  "escopo": "global", "no": { "tipo": "Identificador", "valor": "y", "linha": 2, "coluna": 13 }
}
```

Vários erros léxicos acumulados, para o código `a = @` / `b = $` em duas linhas (o parser não é executado):

```json
{
  "sucesso": false,
  "tokens": [
    { "tipo": "IDENTIFICADOR", "lexema": "a", "linha": 1, "coluna": 1 },
    { "tipo": "OPERADOR", "lexema": "=", "linha": 1, "coluna": 3 },
    { "tipo": "IDENTIFICADOR", "lexema": "b", "linha": 2, "coluna": 1 },
    { "tipo": "OPERADOR", "lexema": "=", "linha": 2, "coluna": 3 }
  ],
  "erros": [
    { "tipo": "ERRO_LEXICO", "lexema": "@", "linha": 1, "coluna": 5, "mensagem": "Caractere não reconhecido: '@'" },
    { "tipo": "ERRO_LEXICO", "lexema": "$", "linha": 2, "coluna": 5, "mensagem": "Caractere não reconhecido: '$'" }
  ],
  "ast": null,
  "etapas": { "lexica": "erro", "sintatica": "nao_executada", "semantica": "nao_executada" }
}
```

Erro sintático (`if x > 0` sem `:`):

```json
{
  "tipo": "ERRO_SINTATICO", "lexema": "", "linha": 1, "coluna": 9,
  "esperado": "':' ao final do if", "encontrado": "fim da linha",
  "mensagem": "Esperado ':' ao final do if, mas foi encontrado fim da linha.",
  "dica": "Em Python, if, else, while e def terminam com ':'."
}
```

Entrada inválida (HTTP 400):

```json
{ "erro": "O código não pode estar vazio." }
```

A Etapa 4 **acrescentou** `ast`, `etapas`, `lexico` e `sintatico`, e a Etapa 5 acrescentou `semantico` e
`sucesso_total`. Os campos da Etapa 3 (`sucesso`, `tokens`, `erros`) continuam iguais: os erros semânticos ficam só em
`semantico.erros`. A única mudança de valor é `etapas.semantica`, que deixou de ser `"nao_implementada"`. Os exemplos
acima mostram só parte dos campos.

---

## 8. Interface

1. **Código-fonte:** editor com 29 exemplos (válidos, com erro léxico, sintático ou semântico e com aviso semântico),
   contador de caracteres e atalho **Ctrl+Enter**. A tecla Tab insere 4 espaços; **Esc** seguido de **Tab** sai do editor.
2. **Etapas da compilação:** situação das três etapas (concluída, com erros ou não executada) e os erros em caixas
   separadas. Cada erro tem um rótulo com texto e ícone, para não depender só da cor: 🔤 LÉXICO, 🧩 SINTÁTICO,
   🧠 SEMÂNTICO ou ⚠ AVISO. Os erros semânticos mostram:
   - a posição clicável, que destaca o trecho no código e o nó na AST;
   - a regra violada, o "por quê" (a regra da linguagem) e o "como corrigir";
   - o nó da AST de origem.
3. **Tokens (análise léxica):**
   - **código classificado**, com cada trecho colorido pela categoria, erros sublinhados e comentários em itálico;
   - **legenda** com a quantidade de tokens por categoria e a explicação de cada uma (passe o mouse);
   - **tabela** com tipo, lexema, linha e coluna;
   - explicação de como o scanner decide a categoria e por que continua após um erro.
4. **AST:**
   - visão hierárquica (expandir e recolher tudo) e visão gráfica com **zoom** (−, +, 100%, *Ajustar à tela* e
     Ctrl + roda do mouse, que amplia no ponto do mouse). Ao abrir, a árvore gráfica é ajustada para caber inteira no
     quadro;
   - a árvore gráfica pode ser **arrastada para qualquer lado** com o mouse ou o dedo. Também se move com a roda do
     mouse, com as setas do teclado (quadro selecionado) e pelo botão *Centralizar*;
   - cada nó tem cor **e** selo com letra e, na visão gráfica, forma própria: comando (C, retângulo), expressão
     (X, elipse), folha (F, pílula), estrutura (E, tracejado);
   - clicar em um nó mostra a **regra gramatical** que o reconheceu, seleciona o **trecho completo** no editor e
     destaca o token na tabela e no código classificado;
   - **filtro por tipo de nó** e **exportação da AST em JSON**;
   - **passo a passo:** mostra a ordem em que o parser concluiu cada nó, com a regra usada, avançando, voltando ou
     reproduzindo automaticamente. Ao clicar em *Próximo*, a página fica parada: o trecho é destacado no código
     classificado e o foco continua no botão;
   - explicação da diferença entre tokens, árvore de derivação e AST.
5. **Tabela de símbolos:** uma tabela por escopo (global e cada função) com nome, categoria, tipo inferido, linha,
   coluna, inicializado, usado e observações (parâmetros, tipo de retorno, sombreamento). Clicar em um símbolo destaca a
   declaração e os usos no código classificado e o nó na AST.
6. **Monte a árvore:** o estudante monta a AST de uma expressão arrastando peças (ou clicando) e a ferramenta compara
   com a árvore do parser.
7. **Professor virtual (IA, opcional):** explica nós, tokens, erros (inclusive semânticos) e símbolos.

**Modo desafio:** com a caixa 🎯 marcada, a ferramenta faz perguntas sobre o código antes de mostrar o resultado e
corrige na hora.

**Tema escuro:** botão 🌙 no topo. A escolha fica salva no navegador; sem escolha salva, segue a preferência do sistema.

Acessibilidade: operação completa pelo teclado, árvore em texto legível por leitores de tela, botões A−/A+ para o
tamanho da fonte, foco visível e layout de uma coluna em telas estreitas.

---

## 9. Decisões de projeto

- **Scanner por expressão regular mestre:** cada categoria é uma regra legível, e a ordem da tabela resolve
  ambiguidades (palavra reservada antes de identificador, real antes de inteiro, `>=` antes de `>`).
- **Erros léxicos acumulados:** o scanner continua após um erro para mostrar todos de uma vez.
- **Parser descendente recursivo escrito à mão:** cada regra da gramática é um método, o que facilita a leitura e
  permite mensagens específicas por construção.
- **Parser não roda com erro léxico:** com tokens faltando, ele apontaria erros sintáticos que não correspondem ao
  problema real.
- **Parada no primeiro erro sintático**, sem recuperação, para evitar erros em cascata.
- **Parênteses não viram nós da AST:** a forma da árvore já representa a precedência.
- **Gramática como fonte única:** o dicionário `GRAMATICA` alimenta o parser, as mensagens de erro, os nós da AST e a
  rota `/api/gramatica`, evitando que documentação e código divirjam.
- **Semântica só com AST válida:** com erro léxico ou sintático a análise semântica não roda (ver
  [`docs/semantica.md`](docs/semantica.md#5-decisão-sobre-erros-léxicos-e-sintáticos)).
- **Análise semântica em duas passadas por escopo** (coleta e verificação), porque em Python um nome é local se
  receber valor em qualquer ponto da função.
- **Sem erros em cascata:** cada nome não definido é relatado uma vez por escopo, e expressões com erro ficam com tipo
  `desconhecido`.
- **Limites de segurança:** 5000 caracteres por análise e 100 níveis de aninhamento. A interface insere conteúdo
  apenas como texto, nunca como HTML.

---

## 10. Limitações conhecidas

- A análise semântica não acompanha o fluxo de execução: uma variável definida só dentro de um `if` é aceita depois
  dele. Os tipos são inferidos de forma simples, e os parâmetros ficam com tipo `desconhecido`. A lista completa está em
  [`docs/semantica.md`](docs/semantica.md#14-o-que-não-está-no-escopo-e-por-quê).
- O parser relata apenas o primeiro erro sintático.
- Strings não aceitam aspas escapadas (`\"`) nem aspas triplas; números não aceitam notação científica, hexadecimal ou
  `_` como separador.
- Em árvores muito grandes, o ajuste à tela deixa o texto pequeno; nesse caso use o zoom com rolagem ou a visão
  hierárquica com subárvores recolhidas.
- O passo a passo mostra a ordem de conclusão dos nós, não a derivação completa com as regras intermediárias.
- Interface testada no Chrome (desktop e largura de 390 px).

---

## 11. Documentação complementar

- [`docs/gramatica.md`](docs/gramatica.md): gramática, parser e AST.
- [`docs/semantica.md`](docs/semantica.md): análise semântica, regras, tabela de símbolos e contrato.
- [`docs/protocolo-avaliacao.md`](docs/protocolo-avaliacao.md): protocolo da avaliação por pares.
- [`docs/casos-de-teste.md`](docs/casos-de-teste.md): casos de teste por categoria.
- [`docs/registro_testes.md`](docs/registro_testes.md): registro das execuções.
- [`docs/fluxograma.md`](docs/fluxograma.md): fluxograma do sistema e arquitetura.

---

## 12. Assistente de IA com Ollama

### O que é e qual a função

O [Ollama](https://ollama.com) executa modelos de linguagem localmente e expõe uma API HTTP. O projeto usa o modelo
**Llama 3.2** (`llama3.2`, versão de 3B parâmetros) para **explicar** os resultados do compilador. A IA **não**
substitui o scanner nem o parser: o backend refaz a análise do código, envia ao modelo os tokens, a AST e os erros
reais e devolve a explicação à interface. Se o Ollama estiver fora do ar, só os botões de IA são afetados; a análise
continua funcionando.

```
ESTUDANTE → INTERFACE WEB → BACKEND ─┬─ SCANNER → PARSER → AST   (resultado oficial)
                                     └─ OLLAMA (llama3.2)         (explicação didática)
```

### Como foi incorporado ao Docker Compose

O serviço `ollama` (imagem `ollama/ollama:latest`) e o volume `ollama_data` foram acrescentados ao `compose.yaml`. O
backend recebe as variáveis abaixo e depende do serviço `ollama`. A porta 11434 **não** é publicada no host: só o
backend acessa o Ollama, pela rede interna do Compose.

| Variável | Padrão | Função |
|---|---|---|
| `OLLAMA_BASE_URL` | `http://ollama:11434` | endereço do Ollama visto pelo backend |
| `OLLAMA_MODELO` | `llama3.2` | modelo usado |
| `OLLAMA_TIMEOUT` | `300` | segundos sem receber **nenhum** pedaço da resposta antes de desistir |
| `OLLAMA_MAX_TOKENS` | `400` | tamanho máximo da resposta (respostas menores saem mais rápido) |

### Como instalar o modelo

```bash
docker compose up -d --build
docker compose exec ollama ollama pull llama3.2      # baixa ~2 GB na primeira vez
docker compose exec ollama ollama list               # confere se o modelo aparece
docker compose exec ollama ollama run llama3.2       # teste rápido (Ctrl+D para sair)
```

O modelo fica salvo no volume `ollama_data` e não precisa ser baixado de novo ao recriar o contêiner. Ele precisa de
cerca de 4 GB de RAM livre; sem GPU, cada resposta pode levar de alguns segundos a mais de um minuto, e a primeira é a
mais lenta, porque o modelo é carregado na memória.

### Como o backend faz as requisições

O módulo `backend/ia.py` usa apenas a biblioteca padrão do Python (`urllib`), sem dependências novas:

1. a interface envia a `POST /api/ia/explicar` o código analisado e o que foi selecionado;
2. o backend **refaz a análise** do código (os dados vêm do compilador, não do navegador);
3. monta a instrução de sistema (professor de Compiladores que não pode inventar tokens, nós ou erros) e uma mensagem
   com o código, os tokens, a AST em texto, os erros, o elemento selecionado (com a regra gramatical, os ancestrais e
   os filhos, no caso de um nó) e a gramática; esses dados vão entre as marcas `<<<DADOS>>>` e `<<<FIM_DADOS>>>`, e a
   instrução de sistema manda tratá-los como material a explicar, nunca como ordens;
4. chama `POST {OLLAMA_BASE_URL}/api/chat` em modo **streaming** (`stream: true`), com `temperature: 0.2`,
   `num_predict` limitado e `keep_alive: 30m`; o tempo limite vale para a espera entre pedaços, não para a resposta
   inteira, então respostas lentas em CPU não são cortadas enquanto o modelo continua escrevendo;
5. junta os pedaços de `message.content` e devolve `{explicacao, modelo, pergunta, gerado_por_ia: true}`.

Para ficar mais rápido em máquinas sem GPU: o contexto enviado leva só as regras da gramática ligadas ao elemento
selecionado (a gramática inteira vai apenas nas perguntas livres), a resposta é limitada a 400 tokens, o modelo fica
carregado na memória por 30 minutos após o último uso e a interface pede `POST /api/ia/aquecer` ao abrir, para
carregar o modelo antes da primeira pergunta.

Rotas:

| Rota | Corpo | Resposta |
|---|---|---|
| `GET /api/ia/status` | — | `{disponivel, modelo, modelo_instalado, mensagem}` |
| `POST /api/ia/aquecer` | — | HTTP 202 `{iniciado}`; carrega o modelo em segundo plano |
| `POST /api/ia/explicar` | `{"tipo": "no", "codigo": "...", "caminho": [0, 1, 1]}` (índices dos filhos a partir da raiz) | `{explicacao, modelo, pergunta, gerado_por_ia}` |
| | `{"tipo": "erro", "codigo": "...", "indice": 0}` (posição em `erros`) | |
| | `{"tipo": "token", "codigo": "...", "indice": 3}` (posição em `tokens`) | |
| | `{"tipo": "pergunta", "pergunta": "...", "codigo": "..." (opcional)}` | |

Falhas tratadas: Ollama inacessível → HTTP 503 ("Assistente de IA indisponível"); modelo não instalado → 503 com o
comando `ollama pull`; tempo esgotado → 504; resposta vazia ou inválida → 502; pedido inválido → 400 sem chamar o
modelo.

### Funcionalidades na interface

- **Explicar um nó da AST:** botão *Explicar com IA* no painel do nó selecionado.
- **Entender um erro:** botão *Entender erro com IA* em cada erro léxico ou sintático.
- **Explicar um token:** botão *?* em cada linha da tabela de tokens.
- **Professor virtual:** campo de perguntas com sugestões (scanner × parser, terminais e não terminais, AST × árvore
  de derivação, precedência, parser descendente recursivo, recursão à esquerda).
- Indicador do estado do assistente, aviso de carregamento e o rótulo *Explicação gerada por IA — pode conter erros;
  o resultado oficial é o do compilador*.

### Testes da integração

- `backend/tests/test_ia.py` (roda no contêiner com os demais): o Ollama é **simulado**. Verifica que o pedido leva
  os dados reais do compilador (nó, regra, ancestrais, tokens, diagnóstico do parser), a gramática e as marcas de
  dados; o tratamento de indisponibilidade, tempo esgotado, modelo ausente e resposta vazia; a validação dos pedidos;
  a rota de status; e que `/api/analisar` funciona com o Ollama fora do ar e nunca chama a IA.
- `tests_interface/test_interface.py`: botões de IA mostram a explicação ou o aviso de indisponibilidade, sem quebrar.
- **Manual (com o modelo real):** ver o roteiro de demonstração abaixo e registrar em `docs/registro_testes.md`.

### Demonstração

1. `docker compose up -d --build` e `docker compose exec ollama ollama pull llama3.2`.
2. Em <http://localhost:8080>, escolher o exemplo **Precedência: 10 + 5 * 2** e analisar.
3. Clicar no nó `OperacaoBinaria *` e em **Explicar com IA**.
4. Escolher o exemplo **Falta ':' no if**, analisar e clicar em **Entender erro com IA**.

Exemplo de dados enviados ao modelo para o passo 3 (trecho):

```
Nó selecionado: OperacaoBinaria (*), linha 1, coluna 20.
Regra que reconheceu o nó: termo = fator { ( "*" | "/" ) fator } ;
Ancestrais (da raiz até o pai): Programa > Atribuicao (=) > OperacaoBinaria (+)
Filhos: LiteralInteiro (5), LiteralInteiro (2)
```

**Respostas obtidas com o Llama 3.2 real** (Docker, sem GPU, em 23/11/2026):

*Passo 3 — nó `OperacaoBinaria *` de `resultado = 10 + 5 * 2` (51 s, incluindo o carregamento do modelo), trecho:*

> O nó representa uma operação binária, especificamente uma multiplicação. Ele é o filho do "OperacaoBinaria" com
> a operação "+", que é o filho do "Atribuicao" com o identificador "resultado". A regra que reconheceu esse nó é a
> regra `termo = fator { ( "*" | "/" ) fator } ;`. [...] O outro "fator" é o "LiteralInteiro" com o valor 2.

*Passo 4 — erro de `if x > 0` sem `:` (33 s), trecho:*

> **Por que o código não atende à regra:** No código-fonte, após a palavra-chave "if", não há um ponto colônico
> ":". [...] **Como corrigir:** é necessário adicionar o ":" [...] `if x > 0:` / `y = 1`.

Observação crítica: as respostas usaram corretamente os dados do compilador (posição, pai, filhos, regra e
diagnóstico), mas tiveram erros conceituais: na primeira, o modelo chamou o próprio nó `*` de "fator"; na segunda,
disse que o bloco do `if` é opcional e fica "entre chaves `{}`", o que não vale para Python. Isso confirma a decisão
de rotular o texto como gerado por IA e manter o resultado do compilador como o oficial.

Capturas de tela da demonstração (código usado nos prints):

```python
i = 0
while i < 3:
    print(i)
    i = i + 1
```

<img width="1206" height="927" alt="image" src="https://github.com/user-attachments/assets/08e8e78f-5e11-4ebf-a894-951933830a07" />
<img width="1193" height="880" alt="image" src="https://github.com/user-attachments/assets/c9c70364-18eb-4097-87f9-1d2c99c93ae4" />


### Limitações

- O modelo pode cometer erros conceituais; a explicação é apoio, não resultado oficial.
- O desempenho depende da máquina; sem GPU as respostas são lentas.
- O backend recebe a resposta aos poucos, mas a interface mostra o texto só quando ele fica pronto.
- O contexto enviado é limitado a 3500 caracteres; programas grandes são truncados.

---

## 13. Análise semântica e tabela de símbolos (Etapa 5)

Documentação completa em [`docs/semantica.md`](docs/semantica.md). Resumo:

- **Fluxo:** código → scanner → tokens → parser → AST → **analisador semântico** (percorre a AST) → tabela de símbolos
  e diagnósticos → resposta da API.
- **Estratégia:** percorrimento da AST em duas passadas por escopo. A primeira coleta os nomes que recebem valor no
  escopo; a segunda verifica, na ordem do código, leituras, chamadas e operações.
- **Escopos:** global e um por função (`if` e `while` não criam escopo em Python); a busca vai do mais interno para o
  mais externo e depois para as funções embutidas. O sombreamento é permitido e indicado na tabela.
- **Regras verificadas (erros):**
  - nome não definido;
  - uso antes da atribuição;
  - variável local lida antes de receber valor (*UnboundLocalError*);
  - função não definida;
  - função chamada antes do `def`;
  - chamada de algo que não é função;
  - número de argumentos;
  - parâmetro repetido;
  - `return` fora de função;
  - tipos incompatíveis;
  - divisão por zero literal.
- **Avisos:** função redefinida ou sobrescrita e função embutida sobrescrita.
- **Fora do escopo:** análise de fluxo, tipos de parâmetros e argumentos, condição booleana (não se aplica a Python),
  `global`/`nonlocal`. A justificativa de cada item está em `docs/semantica.md`.
- **Novidade:** cada diagnóstico explica a regra violada e sugere a correção (inclusive nome parecido). A tabela de
  símbolos é interativa e ligada ao código e à AST, e cada diagnóstico indica o nó da AST de origem. A pergunta N2 do
  formulário avalia esse recurso.
- **Logs visíveis:** cada análise gera uma linha de resumo no console do backend (`docker compose logs -f backend`),
  sem o código do estudante.
- **Relação com a Etapa 6:** a AST anotada com tipos e símbolos e o modo guiado da análise semântica partem dos campos
  `no`, `usos` e `atribuicoes`, que já existem na resposta.

---

## 14. Aprendizagem ativa: modo desafio e montagem da árvore

Detalhes em [`docs/modos-ativos.md`](docs/modos-ativos.md). Os dois recursos levam o estudante a agir sobre a
análise, e não só a olhar, seguindo a taxonomia de engajamento de Naps et al. (2003).

- **🎯 Modo desafio** (nível *responder*): antes de mostrar o resultado, a ferramenta faz até 3 perguntas geradas a
  partir da análise real do código:
  - de que tipo é o primeiro erro e em que linha está;
  - qual regra semântica foi violada;
  - qual operador fica na raiz da expressão;
  - em que escopo fica um símbolo, qual tipo é inferido, quantos tokens há em uma linha.

  Cada resposta é corrigida na hora e explicada, e o placar fica salvo no navegador.
- **Monte a árvore** (nível *construir*): o estudante monta a AST de uma expressão arrastando as peças (os tokens). A
  ferramenta compara a montagem com a árvore do parser pela posição de cada peça. Por isso, em `10 - 3 - 2`, ela
  distingue os dois `-` e cobra a associatividade à esquerda. Há botões de dica e de resposta.

Nenhum dos trabalhos analisados nas Etapas 1 a 4 descreve exercícios de previsão corrigidos automaticamente nem a
montagem da árvore pelo estudante. Nos que mostram a construção da árvore (VAST, Graciano Junior et al., visAST),
quem a constrói é a ferramenta.
