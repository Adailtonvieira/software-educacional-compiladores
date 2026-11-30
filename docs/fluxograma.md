# Fluxograma e arquitetura — Etapas 4 e 5

## Fluxograma do sistema

![Fluxograma](fluxograma.png)

Fonte editável: [`fluxograma.dot`](fluxograma.dot) (Graphviz). Para regenerar:
`dot -Tpng -Gdpi=200 fluxograma.dot -o fluxograma.png`.

- **Verde:** implementado. Inclui entrada, validação no frontend e no backend, scanner, tokens estruturais, parser,
  AST, análise semântica, tabela de símbolos e apresentação.
- **Vermelho:** retorno de erro léxico ou sintático ao usuário.
- **Lilás:** retorno de erro semântico, com a regra violada, a explicação, a sugestão e a tabela de símbolos parcial.
- **Decisões de projeto:**
  - com erro léxico, o parser e a análise semântica **não** são executados;
  - com erro sintático, a análise semântica **não** é executada (`etapas.semantica = "nao_executada"`). Ver
    [`semantica.md`](semantica.md#5-decisão-sobre-erros-léxicos-e-sintáticos).

## Arquitetura

![Arquitetura](arquitetura.png)

Fonte editável: [`arquitetura.dot`](arquitetura.dot).

| Módulo | Responsabilidade |
|---|---|
| `frontend/index.html` | Entrada e exemplos, validação, status das etapas, erros por tipo, tabela de tokens, AST hierárquica e gráfica (arrastável), tabela de símbolos, tema escuro, vínculo nó ↔ token ↔ símbolo ↔ código |
| `backend/app.py` | Rota `POST /api/analisar`, validação da entrada, orquestração do pipeline |
| `backend/analisador/lexico.py` | Scanner (expressão regular mestre) e geração dos tokens estruturais de indentação |
| `backend/analisador/sintatico.py` | Parser descendente recursivo, construção da AST, mensagens de erro sintático |
| `backend/analisador/semantico.py` | Árvore de escopos, tabela de símbolos, regras semânticas, erros e avisos |
| `backend/tests/` | Testes automatizados (pytest) do scanner, do parser, da semântica, da API e da IA |
| `compose.yaml` | Orquestra os contêineres `frontend` (nginx, 8080) e `backend` (Flask, 5000) |
