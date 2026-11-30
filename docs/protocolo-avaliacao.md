# Protocolo de avaliação — Etapa 5

Este protocolo define, **antes da coleta**, como o software será avaliado. Cada decisão metodológica aponta o artigo que
a fundamenta (seção 3). Alterações feitas depois do início da coleta devem ser registradas no histórico, ao final, com a
justificativa.

| Item | Arquivo |
|---|---|
| Perguntas do formulário (fonte única) | `avaliacao/instrumento.json` |
| Script que cria o Google Forms | `avaliacao/criar_formulario.gs` (gerado por `avaliacao/gerar_apps_script.py`) |
| Script de análise do CSV do Forms | `avaliacao/analisar_respostas.py` |
| Testes funcionais e relatório | `avaliacao/testes_funcionais.py` → `avaliacao/resultados/testes_funcionais.md` |
| Casos de teste documentados | `docs/casos-de-teste.md` |
| Registro dos testes reais | `docs/registro_testes.md` |

## 1. Evento-alvo e artigos-modelo

- **Evento-alvo:** EduComp 2027 (Simpósio Brasileiro de Educação em Computação, SBC). Pelo levantamento enviado pelo
  autor, as submissões abrem em 18/01/2027. **Data, limite de páginas e template devem ser confirmados no site oficial
  antes da escrita final.**
- **Alternativa:** ICALT 2027 (IEEE), prazo em 15/01/2027, em inglês.
- **Artigos-modelo** (estrutura da seção de avaliação, forma de relatar o SUS, tamanho de amostra aceito):
  - Graciano Junior et al. (2022), **EduComp**: ferramenta interativa para o ensino de compiladores, já analisada na
    Etapa 4. É o modelo mais próximo de tema e de evento.
  - Silva et al. (2024), SBIE: avaliação de usabilidade de um juiz online autoral com 118 estudantes, usando SUS, SAM e um
    campo aberto. Lido; usado como modelo de relato do SUS por grupo e de análise das respostas abertas.
  - Artigos de ferramentas para ensino de programação avaliadas com estudantes nos anais do EduComp (por exemplo,
    *My Trace Table*, EduComp 2026, e *PseudocodeLab*, EduComp Estendido 2025). **Ainda não lidos na íntegra**: antes da
    escrita do artigo final, ler pelo menos dois e copiar a estrutura de seções e o nível de detalhe do método.

## 2. Objetivo e questões de avaliação

O objetivo é verificar se o software funciona como especificado e se a sua proposta didática é percebida como útil
por estudantes de Computação. O estudo é **descritivo, com um único grupo**, sem grupo de controle.

| ID | Questão de avaliação | Evidência principal |
|---|---|---|
| QA1 | O software produz tokens, AST e mensagens de erro corretos para entradas válidas e inválidas? | Testes funcionais (fato) |
| QA2 | A ligação nó ↔ token ↔ trecho do código ajuda o estudante a relacionar o código com a AST? **(novidade)** | N1, D1, N2, tarefa T3, questão O1 |
| QA3 | As mensagens com esperado / encontrado / dica ajudam a corrigir erros sintáticos? **(novidade)** | D2, D3, tarefas T2 e T5, questões O2 e O3 |
| QA4 | A usabilidade percebida é adequada para uso em sala? | SUS e escala adjetiva |
| QA5 | Quais problemas e melhorias os participantes apontam? | Respostas abertas A1–A4 |

**Pergunta explícita sobre a novidade (N1):** "A ligação entre o nó selecionado na árvore, o token destacado na tabela e
o trecho destacado no código ajudou você a entender como o código-fonte se transforma na árvore sintática (AST)." Escala
de 1 a 5. Ela é complementada pela pergunta comparativa N2 e pelos itens D1 a D7.

## 3. Fundamentação: decisão × artigo

| Decisão | Fundamento |
|---|---|
| Usar o SUS para a usabilidade geral | Escala de 10 itens, rápida, usada em ferramentas educacionais (Brooke, 1996; Silva et al., 2024). |
| Usar a versão brasileira do SUS, com os itens de Lourenço, Carmona e Lopes (2022) | Tradução e adaptação transcultural com 100 estudantes e α de Cronbach de 0,76; evita traduzir os itens por conta própria. |
| Acrescentar a escala adjetiva de 7 pontos e trocar "OK" por "Razoável" | Bangor, Kortum e Miller (2009) mostram que ela se correlaciona com o SUS (r = 0,822) e ajuda a explicar o escore; os próprios autores recomendam substituir "OK" por um termo como "fair". |
| Não usar o adjetivo como substituto do SUS nem converter escores em notas A–F | Bangor et al. (2009) tratam o adjetivo como complemento e apontam que um item único não mede bem uma interface. |
| Comparar o escore médio com 68 só como referência | Média de referência adotada por Silva et al. (2024), com base em Sauro (2011). |
| Incluir tarefas em que o participante responde perguntas e altera o código, não apenas olha a AST | Taxonomia de engajamento de Naps et al. (2003): ver a visualização é o nível mais baixo; responder (*responding*) e modificar (*changing*) são níveis mais ativos. No meta-estudo citado por eles, 10 de 12 experimentos com engajamento ativo tiveram efeito significativo, contra 3 de 9 que só variavam a aparência. |
| Coletar perfil (curso, situação na disciplina, familiaridade com Python) | Naps et al. (2003) recomendam registrar fatores covariantes, como familiaridade com a ferramenta e dados demográficos. |
| Incluir questões objetivas com resposta verificável (O1–O3) | Separar o desempenho observado da percepção; Bangor et al. (2009) relatam participantes que avaliaram bem e falharam nas tarefas, e o inverso. |
| Analisar os itens Likert por mediana e distribuição | Escala ordinal (ressalva também apontada por Aalvik, 2019, na Etapa 4). A média aparece apenas como complemento. |
| Classificar as respostas abertas e contar termos recorrentes | Procedimento de Silva et al. (2024): positivas, negativas ou neutras, e palavras mais frequentes. |
| Não aplicar pré e pós-teste nesta etapa | Exige grupo de controle e mais tempo para sustentar conclusões sobre aprendizagem (Naps et al., 2003). Fica como trabalho futuro. |

## 4. Participantes e recrutamento

- **Público:** estudantes de Ciência da Computação e de Inteligência Artificial que cursam ou já cursaram Compiladores.
  Estudantes que ainda não cursaram podem participar e são analisados em separado (P2).
- **Meta:** 10 a 20 participantes, por conveniência (colegas de turma). O tamanho é comparável ao de avaliações
  exploratórias de ferramentas educacionais, mas não permite inferência estatística.
- **Convite:** mensagem no grupo da turma (Anexo C). Ninguém é obrigado a participar, e não há nota ou benefício
  vinculado à participação.

## 5. Privacidade e ética

- O formulário **não coleta** nome, e-mail, matrícula, idade ou outro dado pessoal, e não exige login no Google.
- A primeira pergunta é o consentimento. Quem marca "Não concordo" vai direto ao fim, e a linha é excluída da análise.
- As respostas abertas pedem que o participante não escreva o próprio nome. Se aparecer algum dado identificável, ele
  é apagado antes de qualquer publicação.
- Os resultados são apresentados apenas de forma agregada. Os rótulos R01, R02... seguem a ordem do CSV e não permitem
  identificar ninguém.
- **Para o artigo no EduComp:** perguntar ao professor se a pesquisa precisa passar pelo Comitê de Ética em Pesquisa
  (CEP). Silva et al. (2024), por exemplo, informam o CAAE da aprovação.

## 6. Materiais

- Software na versão da branch `main` (registrar o hash do commit no dia da coleta), executado com
  `docker compose up -d --build`.
- Navegador Chrome ou Firefox em computador. O uso em celular é registrado (P4), mas não é o foco.
- Formulário no Google Forms criado por `avaliacao/criar_formulario.gs`.
- Assistente de IA (Ollama) **opcional**: só é avaliado por quem o usou (item IA1 com "Não se aplica").

## 7. Procedimento (30 a 40 minutos)

1. **Apresentação (2 min):** objetivo, anonimato e caráter voluntário. Ler o texto do formulário.
2. **Consentimento e perfil (2 min):** seções 1 e 2 do formulário.
3. **Tarefas (15 a 20 min):** o participante faz as tarefas abaixo na ferramenta. Nas sessões presenciais, o observador
   preenche a ficha do Anexo B sem ajudar, a menos que o participante peça. Se ajudar, registra.
4. **Questões objetivas (3 min):** O1 a O3, respondidas com a ferramenta aberta.
5. **Questionários (8 min):** SUS, escala adjetiva, novidade (N1, D1–D7, IA1, N2), objetivos (G1–G8).
6. **Comentários (5 min):** A1 a A4, opcionais.

| Tarefa | Descrição | Nível de engajamento (Naps et al., 2003) | Questão de avaliação |
|---|---|---|---|
| T1 | Analisar um exemplo válido e localizar a AST. | *Viewing* | QA4 |
| T2 | Corrigir o código com erro sintático usando a mensagem. | *Changing* | QA3 |
| T3 | Selecionar um nó e encontrar o token e o trecho correspondentes. | *Responding* | QA2 |
| T4 | Explicar pela AST por que `1 + 2 * 3` resulta em 7 (resposta aberta T4X). | *Responding* | QA2 |
| T5 | Distinguir um erro léxico de um sintático. | *Responding* | QA3 |
| T6 | Repetir T1 usando apenas o teclado. | *Viewing* (acessibilidade) | QA4 |

## 8. Análise

O script `avaliacao/analisar_respostas.py` lê o CSV exportado do Forms e produz tabelas, gráficos e um relatório que
separa três camadas, como pede a Etapa 5:

| Camada | O que entra | Como é medido |
|---|---|---|
| **Fato observado** | Testes funcionais; acertos nas questões objetivas O1–O3; conclusão das tarefas registrada na ficha do observador | Taxa de aprovação por grupo de casos; % de acerto; contagem por categoria |
| **Percepção relatada** | SUS, escala adjetiva, itens Likert, autorrelato das tarefas, respostas abertas | SUS: média, DP, mediana, IIQ, IC 95%; Likert: n, distribuição 1–5, mediana, IIQ, % de 4–5 e média como complemento |
| **Interpretação fundamentada** | Escrita pelo autor | Cada afirmação aponta um dado das camadas anteriores e um artigo da seção 3 |

**Cálculo do SUS (Brooke, 1996):** itens ímpares valem nota − 1; itens pares valem 5 − nota; a soma é multiplicada por
2,5. Respostas com algum item em branco não recebem escore. O formulário torna os itens obrigatórios para evitar isso.

**Critérios definidos antes da coleta** (servem para a discussão, não como teste estatístico):

- A novidade é considerada **bem avaliada** se N1 tiver mediana ≥ 4 e pelo menos 70% de respostas 4 ou 5, **e** se a
  questão objetiva O1 tiver pelo menos 70% de acerto.
- A usabilidade é considerada **adequada** se a média do SUS for ≥ 68.
- Um resultado abaixo desses critérios é relatado como tal, com as respostas abertas que ajudem a explicá-lo.

**Respostas abertas:** cada resposta é classificada como positiva, negativa ou neutra (mistas contam como neutras), como
em Silva et al. (2024). Depois, recebe um ou mais códigos: *ligação nó–token–código*, *mensagens de erro*,
*passo a passo*, *AST gráfica*, *desempenho*, *IA*, *instalação*, *outro*. Se possível, um colega codifica uma parte das
respostas de forma independente, e as divergências são discutidas.

**Comparação por grupos (P2):** apresentada apenas de forma descritiva, porque os grupos tendem a ser pequenos.

## 9. Testes funcionais

- **Automatizados (backend):** 190 testes com pytest (scanner, parser, API e integração com a IA).
- **Automatizados (interface):** 17 testes com Playwright em navegador real.
- **Relatório por grupo:** `avaliacao/testes_funcionais.py` executa pela API os casos CT-01 a CT-59 de
  `docs/casos-de-teste.md`, separados em entradas válidas, erros léxicos, erros sintáticos, validação da entrada e casos de
  borda, e registra esperado × observado.
- **Manuais em ambiente Docker:** `docs/registro_testes.md`.
- Os casos semânticos CT-60 a CT-64 não são executados porque a análise semântica ainda não foi implementada.

## 10. Ameaças à validade

| Tipo | Ameaça | Mitigação ou declaração |
|---|---|---|
| Interna | O autor é colega dos participantes, o que pode gerar respostas mais favoráveis (desejabilidade social). | Formulário anônimo, sem login; o autor não fica olhando a tela nas sessões remotas. |
| Interna | Nas sessões remotas, a conclusão das tarefas é autorrelatada. | Os dados da ficha do observador são analisados à parte e as questões objetivas fornecem um dado verificável. |
| Interna | Ordem fixa das tarefas e aprendizado ao longo da sessão. | Declarado; T6 repete T1 justamente para observar o uso só com teclado. |
| Construto | Itens Likert próprios (G, D, N) não foram validados. | O SUS validado é a medida principal de usabilidade; os itens próprios são analisados item a item, sem somar escores. |
| Construto | Perceber utilidade não é o mesmo que aprender. | Nenhuma conclusão sobre ganho de aprendizagem; sem pré e pós-teste. |
| Externa | Amostra pequena e por conveniência, de uma única instituição. | Não generalizar para outras turmas ou instituições. |
| Externa | Subconjunto de Python e programas curtos (até 5000 caracteres). | Resultados valem apenas para esse escopo. |
| Conclusão | Poucos participantes impedem testes estatísticos confiáveis. | Estatística descritiva; o IC 95% é mostrado para indicar a incerteza. |
| Conclusão | O assistente de IA gera texto com erros conceituais (registrados em `docs/registro_testes.md`). | Avaliado à parte (IA1), com "Não se aplica"; não faz parte da novidade principal. |

## Anexo A — Roteiro entregue ao participante

1. Abra a ferramenta no endereço informado.
2. **T1:** no menu de exemplos, escolha um exemplo válido, clique em "Analisar" e encontre a árvore sintática.
3. **T2:** escolha um exemplo com erro sintático, leia a mensagem e corrija o código até a análise passar.
4. **T3:** clique em um nó da árvore e encontre o token correspondente na tabela e o trecho no código.
5. **T4:** digite `x = 1 + 2 * 3`, analise e explique, pela árvore, por que o resultado é 7.
6. **T5:** analise `x = 3 $ 2` e depois `if x > 1` (sem os dois-pontos). Qual é léxico e qual é sintático?
7. **T6:** repita a T1 sem usar o mouse (Tab, Enter, Ctrl+Enter; Esc e depois Tab para sair do editor).
8. Volte ao formulário e responda às perguntas.

## Anexo B — Ficha do observador (sessões presenciais)

| Sessão (O__) | Tarefa | Concluiu? (sem ajuda / com ajuda / não) | Tempo (min) | Ajuda dada | Observações (dúvidas, comentários espontâneos) |
|---|---|---|---|---|---|
| | T1 | | | | |
| | T2 | | | | |
| | T3 | | | | |
| | T4 | | | | |
| | T5 | | | | |
| | T6 | | | | |

Use como código apenas a ordem da sessão (O01, O02...). A ficha **não é ligada** às respostas do formulário, para
preservar o anonimato: os dados de observação são resumidos à parte (taxa de conclusão e tempo por tarefa). Não anote
nomes.

## Anexo C — Mensagem-convite

> Oi, pessoal! Estou avaliando o software educacional de Compiladores que desenvolvi na disciplina (análise léxica e
> sintática de um subconjunto de Python). Leva de 30 a 40 minutos: você usa a ferramenta por alguns minutos e responde a
> um formulário **anônimo** (não pede nome, e-mail nem matrícula). A participação é voluntária. Link: ______

## Referências

- BANGOR, A.; KORTUM, P.; MILLER, J. Determining what individual SUS scores mean: adding an adjective rating scale.
  *Journal of Usability Studies*, v. 4, n. 3, p. 114–123, 2009.
- BROOKE, J. SUS: a "quick and dirty" usability scale. In: JORDAN, P. W. et al. (ed.). *Usability evaluation in
  industry*. London: Taylor & Francis, 1996. p. 189–194.
- GRACIANO JUNIOR, W. et al. Ferramenta interativa para o ensino de compiladores. In: SIMPÓSIO BRASILEIRO DE EDUCAÇÃO EM
  COMPUTAÇÃO (EDUCOMP), 2., 2022. *Anais* [...]. Porto Alegre: SBC, 2022. p. 224–233. DOI: 10.5753/educomp.2022.19217.
- LOURENÇO, D. F.; CARMONA, E. V.; LOPES, M. H. B. M. Translation and cross-cultural adaptation of the System Usability
  Scale to Brazilian Portuguese. *Aquichan*, v. 22, n. 2, e2228, 2022. DOI: 10.5294/aqui.2022.22.2.8.
- NAPS, T. L. et al. Exploring the role of visualization and engagement in computer science education. *ACM SIGCSE
  Bulletin*, v. 35, n. 2, p. 131–152, 2003. DOI: 10.1145/960568.782998.
- SILVA, L. L. M. et al. Juiz online focado no ensino de programação: uma análise de usabilidade de ferramenta autoral.
  In: SIMPÓSIO BRASILEIRO DE INFORMÁTICA NA EDUCAÇÃO (SBIE), 35., 2024. *Anais* [...]. Porto Alegre: SBC, 2024.
  p. 1234–1247. DOI: 10.5753/sbie.2024.242421.

## Histórico de alterações

| Data | Alteração | Justificativa |
|---|---|---|
| 29/11/2026 | Versão inicial (Etapa 5) | — |
