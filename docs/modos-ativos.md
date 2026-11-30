# Modos de aprendizagem ativa: desafio e montagem da árvore

Dois recursos fazem o estudante **agir** sobre a análise, em vez de só olhar o resultado. Eles se apoiam na taxonomia
de engajamento de Naps et al. (2003). Segundo essa taxonomia, uma visualização tem pouco valor educacional se o
estudante só a observa. No meta-estudo citado pelos autores, 10 de 12 experimentos com engajamento ativo tiveram efeito
significativo, contra 3 de 9 que só variavam a aparência da visualização.

| Recurso | Nível de engajamento (Naps et al., 2003) | O que o estudante faz |
|---|---|---|
| Visualizações já existentes (tokens, AST, tabela de símbolos) | *viewing* (ver) | observa e navega |
| **Modo desafio** | *responding* (responder) | prevê o resultado antes de vê-lo e recebe correção na hora |
| **Monte a árvore** | *constructing* (construir) | monta a AST com as próprias mãos e a compara com a do parser |

## 1. Por que isso diferencia o projeto

Nenhum dos nove trabalhos analisados nas Etapas 1 a 4 descreve estes recursos:

- O VAST e a ferramenta de Graciano Junior et al. (2022) **animam** a construção da árvore, e o visAST mostra a
  avaliação passo a passo. Nos três casos, quem constrói a árvore é a ferramenta.
- Nenhuma ferramenta pede que o estudante **preveja** o resultado antes de vê-lo nem verifica uma árvore **montada
  pelo estudante**.
- O JSimples, o ChocoPy, o Cool, a UFCLang e a LAILA não trazem exercícios corrigidos automaticamente dentro da
  ferramenta.

No artigo, a afirmação correta é "não descrito nos trabalhos analisados", e não "inédito".

## 2. Modo desafio

**Como usar.** Marque **🎯 Modo desafio** ao lado do botão *Analisar código*. Ao analisar, o resultado fica escondido
e aparecem até 3 perguntas sobre o código. Depois de responder, cada pergunta mostra se a resposta estava certa, qual
era a certa e uma explicação. Há também um link que leva ao trecho do código. O resultado completo é liberado em
seguida.

**De onde vêm as perguntas.** O backend (`backend/desafios.py`, rota `POST /api/desafios`) gera as perguntas a partir
da análise real do código. A resposta certa é sempre a do compilador do projeto. A primeira pergunta é sempre sobre o
tipo do primeiro erro. As demais dependem do código:

| Tipo | Quando aparece | Exemplo de pergunta | Base da resposta |
|---|---|---|---|
| `fase` | sempre | "Este código tem erro? Se tiver, de que tipo é o primeiro?" | `etapas` e o primeiro erro |
| `linha_erro` | há erro e o código tem 2 ou mais linhas | "Em que linha está o primeiro erro?" | posição do primeiro erro |
| `regra` | há erro semântico | "Qual regra semântica o código viola na linha 3?" | `regra` do diagnóstico |
| `raiz` | atribuição com 2 ou mais operadores | "Qual operador fica na RAIZ da expressão?" | nó raiz do lado direito na AST |
| `escopo` | há função com parâmetro ou variável local | "Em qual escopo fica o símbolo 'x'?" | tabela de símbolos |
| `tipo` | variável com tipo inferido conhecido | "Qual tipo o analisador infere para 'x'?" | tabela de símbolos |
| `tokens` | linha com 3 a 12 tokens | "Quantos tokens o scanner produz na linha 1?" | lista de tokens |

**Detalhes de cada pergunta:**

- Na pergunta `raiz`, as opções incluem a coluna de cada operador. Assim, em `10 - 3 - 2`, o estudante precisa
  escolher qual dos dois `-` fica na raiz, o que testa a associatividade.
- A explicação diferencia três casos: precedência, parênteses e associatividade à esquerda.
- O mesmo código gera sempre o mesmo desafio: a ordem das opções é embaralhada com uma semente tirada do próprio código.

**Placar.** O total de acertos fica salvo no navegador e pode ser zerado. Ele não é enviado a nenhum servidor.

**Limitação conhecida.** A resposta certa vem junto com as perguntas, na mesma resposta da API, para que a correção
funcione sem outra requisição. O modo serve para **estudar**, não como prova: quem abrir as ferramentas do
navegador consegue ver as respostas.

## 3. Monte a árvore

**Como usar.**

1. Na seção **6. Monte a árvore**, escolha uma expressão pronta, digite uma expressão ou clique em *Usar expressão do
   meu código*. Esse botão pega a primeira atribuição com operador do código analisado.
2. Clique em *Começar*. As peças são os tokens da expressão, menos os parênteses (que não viram nós).
3. Para colocar uma peça, arraste-a até uma vaga ou clique nela e depois na vaga. O clique funciona com teclado e em
   tela de toque. Um operador abre duas vagas: esquerda e direita. Números e nomes são folhas.
4. Clique em *Verificar*. Cada nó recebe a marca ✔ certo ou ✘ errado, e o resumo diz quantos nós estão no lugar
   certo.

*Dica* revela a raiz e explica por quê. *Mostrar resposta* monta a árvore do parser, e *Recomeçar* limpa a montagem.

**Como a verificação funciona.**

- A expressão é analisada pelo próprio parser, como `resultado = <expressão>`.
- A árvore montada é comparada nó a nó com o lado direito da AST, pela **posição** (linha e coluna) de cada peça.
- Por isso, em `10 - 3 - 2`, colocar o primeiro `-` na raiz conta como erro (associatividade à esquerda), e em
  `(1 + 2) * 3` a raiz certa é o `*`.

**O que ainda não é aceito.**

- Chamadas de função e sinal unário (`-x`): a ferramenta avisa quando aparecem.
- Expressões inválidas: a ferramenta mostra a mensagem do parser.

## 4. Testes

- `backend/tests/test_desafios.py` (17 testes):
  - tipo de erro em cada fase;
  - raiz igual à da AST em 5 expressões (precedência, parênteses e associatividade), com explicação coerente;
  - linha do erro, regra, escopo, tipo e quantidade de tokens conferidos com o scanner e o analisador;
  - determinismo;
  - rota e validação de entrada.
- `tests_interface/test_interface.py` (+10 testes):
  - resultado escondido até responder;
  - correção, explicação e placar;
  - marcação de resposta errada;
  - fluxo normal sem o modo;
  - árvore correta montada com cliques;
  - raiz errada e dica;
  - os dois `-` de `10 - 3 - 2` distinguidos;
  - arrastar e mostrar resposta;
  - expressão não suportada ou inválida;
  - expressão tirada do código.

## 5. Uso na avaliação

- No roteiro (protocolo, Anexo A), estes recursos podem entrar como tarefas opcionais: responder a um desafio e montar
  a árvore de `10 - 3 - 2`. Nas sessões presenciais, o observador registra o número de acertos e de tentativas.
- O formulário continua com 8 perguntas. A pergunta N1, sobre as visualizações ligadas, e a resposta aberta A1 cobrem
  a percepção desses recursos. Se o professor permitir um formulário maior, uma pergunta específica seria: "Montar a
  árvore e prever o resultado antes de vê-lo me ajudou a entender a precedência e a associatividade" (escala de 1 a 5).

## 6. Demonstração

| Modo desafio corrigido | Montagem da árvore de `10 - 3 - 2` verificada |
|---|---|
| ![Modo desafio](demonstracao/modo_desafio.png) | ![Monte a árvore](demonstracao/montar_arvore.png) |
