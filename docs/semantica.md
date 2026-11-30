# Análise semântica e tabela de símbolos (Etapa 5)

O scanner identifica as palavras soltas. O parser verifica como elas se organizam em frases e monta a AST. O
**analisador semântico** percorre essa AST e verifica se o programa **faz sentido** segundo as regras de significado
do Python.

O código está em `backend/analisador/semantico.py`. Os testes estão em `backend/tests/test_semantico.py` e
`backend/tests/test_api_etapa5.py`.

## 1. Escopo da análise semântica

A linguagem analisada é um subconjunto de Python, que é **dinâmico**. Isso muda o significado de algumas
verificações clássicas de C ou Java:

- **Declarar = atribuir.** Em Python, uma variável passa a existir quando recebe um valor com `=`. Por isso, "não
  declarado" significa "nunca recebeu valor no escopo visível".
- **Não há tipos declarados.** Os tipos são **inferidos** a partir dos valores atribuídos. Quando não é possível saber
  o tipo (parâmetros, por exemplo), ele fica `desconhecido` e nenhuma regra de tipo é aplicada a ele.
- **Só funções criam escopo.** `if` e `while` não criam escopo; `def` cria.

### 1.1 Regras implementadas

| Código da regra | Gravidade | O que verifica | Exemplo que viola |
|---|---|---|---|
| `IDENTIFICADOR_NAO_DEFINIDO` | erro | nome lido sem ter recebido valor em nenhum escopo visível nem ser embutido | `y = x + 1` |
| `USO_ANTES_DA_ATRIBUICAO` | erro | nome lido antes da primeira atribuição no mesmo escopo | `print(x)` e depois `x = 1` |
| `LOCAL_USADA_ANTES_DA_ATRIBUICAO` | erro | nome que é local na função (recebe valor nela) lido antes de receber valor, mesmo existindo um global com o mesmo nome (*UnboundLocalError*) | `total = 0` e, numa função, `total = total + v` |
| `FUNCAO_NAO_DEFINIDA` | erro | chamada de nome que não existe | `r = f(2)` |
| `FUNCAO_USADA_ANTES_DA_DEFINICAO` | erro | chamada, no nível do módulo, antes da linha do `def` | `r = dobro(4)` antes de `def dobro` |
| `NAO_E_FUNCAO` | erro | chamada de uma variável cujo tipo conhecido não é função | `x = 3` e depois `x(2)` |
| `NUMERO_DE_ARGUMENTOS` | erro | quantidade de argumentos diferente da quantidade de parâmetros (também nas funções embutidas) | `soma(1)` com `def soma(a, b)` |
| `PARAMETRO_DUPLICADO` | erro | mesmo nome declarado duas vezes como parâmetro (redeclaração no mesmo escopo) | `def f(a, a):` |
| `RETORNO_FORA_DE_FUNCAO` | erro | `return` fora do corpo de um `def` | `return 1` no módulo |
| `TIPOS_INCOMPATIVEIS` | erro | operador aplicado a tipos que ele não aceita (tabela da seção 1.3) | `"a" + 1`, `"a" < 1`, `-"a"` |
| `DIVISAO_POR_ZERO` | erro | divisão em que o divisor é o literal `0` ou `0.0` | `x = 10 / 0` |
| `REDEFINICAO_DE_FUNCAO` | aviso | `def` repetido com o mesmo nome, ou variável que sobrescreve uma função | dois `def area(...)` |
| `NOME_EMBUTIDO_SOBRESCRITO` | aviso | atribuição ou `def` com o nome de uma função embutida | `len = 3` |

Os **avisos** apontam código que o Python aceita, mas que costuma ser engano. Eles não fazem a análise semântica
falhar (`semantico.sucesso` continua `true`).

O catálogo, com o título e a explicação de cada regra, também é devolvido por `GET /api/semantica/regras`.

### 1.2 Funções embutidas aceitas

| Função | Argumentos | Tipo de retorno |
|---|---|---|
| `print` | 0 ou mais | `None` |
| `input` | 0 ou 1 | `str` |
| `int`, `float`, `str`, `bool` | 0 ou 1 | o próprio tipo |
| `len` | 1 | `int` |
| `abs` | 1 | `desconhecido` |

### 1.3 Regras de tipo

Os tipos inferidos são `int`, `float`, `str`, `bool`, `None`, `função` e `desconhecido`. `bool` conta como número,
como no Python (`True + 1` é válido).

| Operador | Combinações aceitas | Tipo do resultado |
|---|---|---|
| `+` | número + número; `str` + `str` | `float` se houver `float`, senão `int`; `str` |
| `-` | número − número | `float` se houver `float`, senão `int` |
| `*` | número × número; `str` × `int` (ou `int` × `str`) | número; `str` |
| `/` | número ÷ número | sempre `float` |
| `<` `>` `<=` `>=` | número com número; `str` com `str` | `bool` |
| `==` `!=` | qualquer combinação | `bool` |
| `-x`, `+x` (unário) | número | o mesmo tipo (`bool` vira `int`) |

O tipo de uma variável é o tipo de sua última atribuição, **desde que todas as atribuições até aquele ponto tenham o
mesmo tipo**. Se houver tipos diferentes (`x = 1` e depois `x = "a"` dentro de um `if`), o tipo fica `desconhecido`.
Essa escolha evita falsos positivos, já que a análise não acompanha os caminhos de execução.

O tipo de retorno de uma função é o tipo comum de todos os seus `return`. Uma função sem `return` (ou com `return`
vazio) retorna `None`. Se os `return` tiverem tipos diferentes, o retorno é `desconhecido`. Por isso,
`x = print(1) + 1` gera `TIPOS_INCOMPATIVEIS` (`None + int`).

### 1.4 O que NÃO está no escopo (e por quê)

| Não implementado | Justificativa |
|---|---|
| Análise de fluxo (variável definida só em um ramo do `if`, ou só dentro de um `while` que pode não executar) | Exige um grafo de fluxo de controle; fica para trabalho futuro. Esses casos são aceitos. |
| Verificação, no momento da chamada, de globais usadas dentro de funções | Um nome global usado no corpo de uma função é aceito se receber valor **em qualquer ponto** do módulo, porque o corpo só roda quando a função é chamada. |
| Tipos dos argumentos e dos parâmetros | Parâmetros não têm tipo declarado em Python; seriam necessárias anotações (*type hints*), que estão fora do subconjunto. |
| Condição de `if`/`while` booleana | Em Python, qualquer valor pode ser condição (*truthiness*), então essa regra não se aplica. |
| Redeclaração de variável | Reatribuir uma variável é permitido em Python. A redeclaração verificada é a de parâmetros (`PARAMETRO_DUPLICADO`). |
| `global`, `nonlocal`, sobrecarga, conversões implícitas complexas, genéricos | Fora do subconjunto da linguagem. |
| Variável atribuída e nunca usada | Aparece na tabela (coluna "usado"), mas não gera aviso, para não poluir exemplos didáticos curtos. |
| Divisão por zero quando o divisor é uma expressão ou variável | Exigiria avaliar valores, o que já é execução. Só o literal zero é detectado. |

## 2. Estratégia: percorrimento da AST em duas passadas por escopo

**Abordagem:** *tree walk* sobre a AST da Etapa 4, mantendo a tabela de símbolos como estado. É a forma mais didática:
cada tipo de nó tem um trecho de código com as regras que se aplicam a ele.

**Por que duas passadas?** A regra de escopo do Python depende do corpo inteiro da função. Se um nome recebe valor em
qualquer ponto da função, ele é local desde a primeira linha. Por isso:

1. **Coleta** (`_coletar`): para cada escopo, registra os nomes que recebem valor nele (atribuições e `def`, inclusive
   dentro de `if` e `while`), com a posição da primeira ocorrência. Os parâmetros entram ao abrir o escopo da função.
2. **Verificação** (`_comando`, `_expressao`): percorre os comandos na ordem do código, mantendo em cada escopo o
   conjunto de nomes que **já** receberam valor. A cada leitura de nome, chamada ou operação, aplica as regras da
   seção 1.

**Busca de nomes** (`_resolver`): procura do escopo mais interno para o mais externo e, por fim, nas funções embutidas.
Os casos são:

- nome local já definido: ok;
- nome local ainda não definido: `USO_ANTES_DA_ATRIBUICAO`, `LOCAL_USADA_...` ou `FUNCAO_USADA_ANTES_DA_DEFINICAO`;
- nome de escopo externo: ok;
- nome embutido: ok;
- nenhum dos anteriores: `IDENTIFICADOR_NAO_DEFINIDO` ou `FUNCAO_NAO_DEFINIDA`.

**Funções:** o nome é marcado como definido **antes** de analisar o corpo, o que permite recursão. Uma função pode
chamar outra definida mais abaixo no arquivo, desde que a chamada esteja dentro de um corpo de função.

**Tecnologia:** Python puro, no mesmo backend Flask, sem bibliotecas adicionais. A única importação extra é `difflib`,
da biblioteca padrão, usada para sugerir nomes parecidos ("Você quis dizer 'total'?").

**Posição do nome da função:** a AST da Etapa 4 guarda a posição do `def`. Para não alterar o formato dos nós (e os
testes da Etapa 4), o analisador recebe também a lista de tokens e usa o identificador logo após o `def`.

## 3. Tabela de símbolos

### 3.1 Estrutura

- **Árvore de escopos:** cada `Escopo` tem nome, tipo (`global` ou `funcao`), linha, ponteiro para o escopo pai e um
  dicionário `nome → Simbolo`.
- **Busca:** sobe pelos pais até o escopo global, depois consulta as embutidas.
- **Sombreamento:** permitido, como no Python. Quando um parâmetro ou variável local tem o nome de um símbolo de escopo
  externo, o atributo `sombreia` indica qual escopo foi escondido.

### 3.2 Atributos de cada símbolo (`semantico.tabelaSimbolos[]`)

| Atributo | Descrição |
|---|---|
| `nome` | identificador |
| `categoria` | `variavel`, `parametro` ou `funcao` |
| `tipo` | tipos inferidos (ex.: `int`, `int \| str`), `desconhecido` (parâmetros) ou `função` |
| `escopo` | `global` ou o nome da função (`externa.interna` para funções aninhadas) |
| `linha`, `coluna` | posição da primeira declaração (para funções, a posição do nome) |
| `inicializado` | sempre `true`: em Python, declarar é atribuir um valor |
| `usado`, `usos` | se foi lido e as posições das leituras |
| `atribuicoes` | posições e tipos de cada atribuição |
| `sombreia` | escopo cujo símbolo de mesmo nome é escondido, ou `null` |
| `no` | `{tipo, linha, coluna}` do nó da AST que declarou o símbolo |
| `parametros`, `aridade`, `tipo_retorno` | só para funções |

`semantico.escopos[]` lista os escopos na ordem em que foram abertos: `{nome, tipo, linha, pai, simbolos}`.

### 3.3 Exemplo

```python
x = 10
def dobro(x):
    r = x * 2
    return r
print(dobro(x))
```

| Escopo | Nome | Categoria | Tipo | Linha:coluna | Usado | Observação |
|---|---|---|---|---|---|---|
| global | `x` | variável | `int` | 1:1 | sim | — |
| global | `dobro` | função | `função` | 2:5 | sim | parâmetros (x); retorna `desconhecido` |
| dobro (dentro de global) | `x` | parâmetro | `desconhecido` | 2:11 | sim | esconde `x` do escopo global |
| dobro (dentro de global) | `r` | variável | `desconhecido` | 3:5 | sim | — |

### 3.4 Apresentação na interface

A seção **5. Tabela de símbolos** tem uma tabela por escopo, com título "Escopo global" ou "Escopo da função *f*
(linha *n*) — dentro de: *pai*". As colunas são: nome, categoria, tipo, linha, coluna, inicializado, usado (com o
número de usos), observações e um botão de IA. Clicar em uma linha:

- destaca a declaração (contorno cheio) e os usos e atribuições (contorno tracejado) no código classificado;
- destaca o nó da AST que declarou o símbolo;
- seleciona o nome no editor.

Símbolos envolvidos em um erro semântico recebem o marcador ⚠.

## 4. Contrato de comunicação

A Etapa 5 **acrescenta** o bloco `semantico` e o campo `sucesso_total`. Os campos das Etapas 3 e 4 não mudam: `sucesso`
e `erros` do topo continuam se referindo às análises léxica e sintática. A única mudança de valor é
`etapas.semantica`, que antes era sempre `"nao_implementada"` e agora vale `"ok"`, `"erro"` ou `"nao_executada"`.

```json
{
  "sucesso": true,
  "tokens": ["..."],
  "erros": [],
  "ast": { "tipo": "Programa", "filhos": ["..."] },
  "etapas": { "lexica": "ok", "sintatica": "ok", "semantica": "erro" },
  "lexico": { "sucesso": true, "tokens": ["..."], "erros": [] },
  "sintatico": { "executado": true, "sucesso": true, "ast": {"...": "..."}, "erros": [], "tokens_consumidos": 8, "motivo": null },
  "semantico": {
    "executado": true,
    "sucesso": false,
    "tabelaSimbolos": [
      { "nome": "x", "categoria": "variavel", "tipo": "int", "escopo": "global", "linha": 1, "coluna": 1,
        "inicializado": true, "usado": true, "usos": [{"linha": 2, "coluna": 9}],
        "atribuicoes": [{"linha": 1, "coluna": 1, "tipo": "int"}], "sombreia": null,
        "no": {"tipo": "Identificador", "linha": 1, "coluna": 1} },
      { "nome": "total", "categoria": "variavel", "tipo": "desconhecido", "escopo": "global", "linha": 2, "coluna": 1, "...": "..." }
    ],
    "escopos": [{ "nome": "global", "tipo": "global", "linha": 1, "pai": null, "simbolos": ["x", "total"] }],
    "erros": [
      {
        "tipo": "ERRO_SEMANTICO", "gravidade": "erro",
        "regra": "IDENTIFICADOR_NAO_DEFINIDO", "titulo": "Nome não definido",
        "lexema": "y", "linha": 2, "coluna": 13,
        "inicio": {"linha": 2, "coluna": 13}, "fim": {"linha": 2, "coluna": 13},
        "mensagem": "Erro semântico na linha 2, coluna 13: o nome 'y' foi usado, mas não recebeu valor neste escopo nem em escopos externos.",
        "explicacao": "Em Python, uma variável só existe depois de receber um valor com '='. ...",
        "dica": "Atribua um valor antes de usá-lo, por exemplo 'y = 0'.",
        "escopo": "global",
        "no": {"tipo": "Identificador", "valor": "y", "linha": 2, "coluna": 13}
      }
    ],
    "avisos": [],
    "motivo": null
  },
  "sucesso_total": false
}
```

(Saída real para `x = 10` / `total = x + y`, com partes omitidas.)

| Campo de `semantico` | Descrição |
|---|---|
| `executado` | `false` quando há erro léxico ou sintático |
| `sucesso` | `true` se executou e não há **erros** (avisos não contam) |
| `tabelaSimbolos` | lista de símbolos (seção 3.2). Também vem preenchida quando há erros semânticos (tabela parcial) |
| `escopos` | árvore de escopos |
| `erros` / `avisos` | diagnósticos com `tipo` `ERRO_SEMANTICO` ou `AVISO_SEMANTICO`, ordenados por posição |
| `motivo` | por que não foi executada, ou `null` |

**Diagnóstico semântico:** `tipo`, `gravidade`, `regra` (código), `titulo`, `lexema`, `linha`, `coluna`, `inicio` e
`fim` (trecho do nó, para destaque), `mensagem` (com linha e coluna), `explicacao` (a regra da linguagem), `dica`
(sugestão de correção), `escopo` e `no` (o nó da AST que originou o diagnóstico).

## 5. Decisão sobre erros léxicos e sintáticos

**A análise semântica só é executada quando não há erros léxicos nem sintáticos.**

- **Por quê:** sem uma AST completa, a coleta de nomes ficaria incompleta. Isso geraria falsos "nome não definido" e
  esconderia os erros reais.
- **Como é comunicado:**
  - `semantico.executado = false`, `semantico.motivo` com o motivo e `etapas.semantica = "nao_executada"`;
  - na interface, o selo "Semântica: não executada", uma caixa explicando o motivo e a mensagem na seção da tabela de
    símbolos.
- **Testes:**
  - `test_erro_sintatico_nao_executa_semantica` e `test_erro_lexico_nao_executa_sintatica_nem_semantica` (API);
  - `test_semantica_nao_executada_com_erro_sintatico` (interface);
  - CT-73 (testes funcionais).

Os erros léxicos e sintáticos continuam sendo apresentados como nas Etapas 3 e 4.

## 6. Tratamento dos erros semânticos

- **Sem parar no primeiro erro:** a análise continua e relata todos os diagnósticos, ordenados por posição.
- **Sem cascata:**
  - cada nome não definido é relatado **uma vez por escopo**, mesmo que apareça várias vezes;
  - uma expressão com erro, ou de tipo desconhecido, vira `desconhecido`, e nenhuma regra de tipo é aplicada sobre
    ela. Assim, `y = z + 1` e `w = z * "a"` geram um único erro (sobre `z`).
- **Mensagem didática em três partes:** o que aconteceu (`mensagem`), por que é proibido (`explicacao`) e como corrigir
  (`dica`, com sugestão de nome parecido quando existe).
- **Nada interno exposto:** sem *stack trace* nem caminhos de arquivo. Falhas inesperadas viram HTTP 500 com mensagem
  genérica e ficam registradas apenas no log do servidor.

## 7. Exemplos de entrada e saída

| Entrada | Resultado semântico |
|---|---|
| `resultado = 10 + 5 * 2` | ok; `resultado: int`, global, 1:1 |
| `x = 10` / `total = x + y` | `IDENTIFICADOR_NAO_DEFINIDO` em 2:13 (`y`) |
| `total = 1` / `print(totl)` | `IDENTIFICADOR_NAO_DEFINIDO` em 2:7, dica "Você quis dizer 'total'?" |
| `nome = "Ana"` / `idade = 20` / `mensagem = nome + idade` | `TIPOS_INCOMPATIVEIS` em 3:17: "o operador '+' não pode ser aplicado a 'str' e 'int'" |
| `def soma(a, b): ...` / `r = soma(1)` | `NUMERO_DE_ARGUMENTOS`: a função tem 2 parâmetros e foi chamada com 1 argumento |
| `r = dobro(4)` / `def dobro(n): ...` | `FUNCAO_USADA_ANTES_DA_DEFINICAO`: mover o `def` para antes da linha 1 |
| `total = 0` / `def somar(v):` / `    total = total + v` | `LOCAL_USADA_ANTES_DA_ATRIBUICAO` em 4:13 |
| `x = 5` / `return x` | `RETORNO_FORA_DE_FUNCAO` em 2:1 |
| `def f(a, a): ...` | `PARAMETRO_DUPLICADO` em 1:10 |
| dois `def area(...)` | aviso `REDEFINICAO_DE_FUNCAO`; semântica com sucesso |

Todos esses exemplos estão no menu da interface, nos grupos "Erros semânticos" e "Avisos semânticos".

## 8. Testes

| Arquivo | Testes | O que cobre |
|---|---|---|
| `backend/tests/test_semantico.py` | 66 | Para cada regra, casos positivo e negativo. Também cobre escopos aninhados, sombreamento, recursão, tipos (válidos e inválidos), ausência de cascata, sugestão de nome, atributos da tabela, posições da tabela e dos erros iguais às dos nós da AST, campos do contrato e bordas (só comentários, só expressões, programa combinado). |
| `backend/tests/test_api_etapa5.py` | 10 | Contrato do bloco `semantico`, tabela parcial com erro, campos das Etapas 3 e 4 preservados, erro sintático ou léxico não executa a semântica, avisos não impedem o sucesso, HTTP 400, nenhum detalhe interno exposto, rota de regras, entrada grande. |
| `backend/tests/test_ia.py` | +3 | Explicação de erro semântico e de símbolo com dados reais. |
| `tests_interface/test_interface.py` | +11 | Tabela por escopo, erro com regra, posição e sugestão, rótulos distintos léxico × sintático × semântico, semântica não executada, destaque de símbolo e de erro no código e na AST, posições da tabela iguais às dos tokens, entrada grande, tema escuro, arrastar a árvore, passo a passo sem rolar a página. |
| `avaliacao/testes_funcionais.py` | 55 casos | Relatório por grupo, incluindo os casos semânticos CT-60 a CT-73. |

Comandos e resultados em [`registro_testes.md`](registro_testes.md).

Dois testes da Etapa 4 tiveram a expectativa de `etapas.semantica` atualizada de `"nao_implementada"` para o novo
valor (`"ok"` ou `"nao_executada"`). A mudança é intencional, porque a etapa agora existe, e está comentada no código
dos testes. Nenhum outro teste das Etapas 3 e 4 foi alterado.

## 9. Logs visíveis

Cada análise registra uma linha no console do backend (`docker compose logs -f backend`). A linha traz o tamanho do
código, o número de tokens, a situação de cada etapa, o número de símbolos, as regras violadas e o número de avisos.
O código do estudante **não** é registrado. Exemplo:

```
2026-11-29 23:53:48 [INFO] analisador: análise: 136 caracteres, 50 tokens | léxica=ok sintática=ok semântica=erro | símbolos=9 erros semânticos=['IDENTIFICADOR_NAO_DEFINIDO', 'FUNCAO_USADA_ANTES_DA_DEFINICAO', 'DIVISAO_POR_ZERO'] avisos=0
```

Para pedir ajuda a uma IA, copie essa linha junto com o código e a mensagem de erro exibida.

## 10. Novidade desta etapa

A proposta segue a das etapas anteriores: **visualizações ligadas entre si e mensagens que explicam a regra violada**.
Na Etapa 5, ela se estende à semântica:

1. **Diagnóstico em três partes:** o que aconteceu, a regra da linguagem violada (com o nome do erro que o Python daria,
   como `NameError` ou `UnboundLocalError`) e como corrigir, incluindo sugestão de nome parecido.
2. **Tabela de símbolos interativa por escopo,** ligada ao código e à AST: um clique destaca a declaração, os usos e o
   nó que originou o símbolo. Cada diagnóstico indica o nó da AST de origem, que também pode ser destacado.
3. **Regras próprias do Python** que confundem iniciantes e raramente aparecem em ferramentas didáticas baseadas em C
   ou Java: variável local lida antes da atribuição (*UnboundLocalError*) e função chamada antes do `def`.

Nos artigos analisados na Etapa 4, a tabela de símbolos e os erros semânticos aparecem no JSimples (Ragazzo, 2025),
mas não a ligação visual entre AST, tabela de símbolos e código nem a explicação da regra violada. Essa comparação será
detalhada no artigo; não se afirma aqui que nenhuma ferramenta faça isso.

**Pergunta do formulário ligada à novidade:** N2 — "As mensagens de erro, que explicam a regra violada e sugerem a
correção, ajudaram você a entender e corrigir os erros." (escala de 1 a 5; ver `avaliacao/instrumento.json`).

## 11. Relação com a Etapa 6

A Etapa 6 vai elaborar a representação semântica: uma **AST anotada** (cada nó com seu tipo inferido e o símbolo a que
se refere), as relações entre identificadores e declarações e uma experiência didática ampliada, por exemplo um modo
guiado da análise semântica passo a passo. A base para isso já existe: os diagnósticos e os símbolos guardam o nó da
AST de origem, e os usos de cada símbolo são registrados.

## 12. Demonstração

Capturas da interface real, geradas com o Playwright em 30/11/2026:

| Erro semântico com regra, explicação e sugestão | Tabela de símbolos por escopo |
|---|---|
| ![Erro semântico](demonstracao/etapa5_erro_semantico.png) | ![Tabela de símbolos](demonstracao/etapa5_tabela_simbolos.png) |

| Símbolo selecionado: declaração (contorno cheio) e uso (tracejado) | Tema escuro e árvore gráfica arrastável |
|---|---|
| ![Destaque do símbolo](demonstracao/etapa5_destaque_simbolo.png) | ![Tema escuro](demonstracao/etapa5_tema_escuro_arvore.png) |

Roteiro sugerido para a demonstração ao vivo:

1. Escolha "Escopos e sombreamento", analise e clique no parâmetro `x` da tabela de símbolos.
2. Escolha "Tipos incompatíveis" e clique em "Origem na AST".
3. Escolha "Local usada antes da atribuição" e corrija o código.
4. Escolha um exemplo de erro sintático e mostre que a semântica não é executada.
5. Alterne o tema escuro e arraste a árvore gráfica.
