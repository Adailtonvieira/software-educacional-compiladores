# Avaliação (Etapa 5)

O método, a fundamentação e as ameaças à validade estão em [`docs/protocolo-avaliacao.md`](../docs/protocolo-avaliacao.md).

## 1. Testes funcionais

```bash
PYTHONPATH=backend python avaliacao/testes_funcionais.py
```

O script grava `avaliacao/resultados/testes_funcionais.md` (esperado × observado e taxa de aprovação por grupo).

## 2. Criar o formulário no Google Forms

O formulário tem **8 perguntas**, mais a confirmação de consentimento:

| ID | Pergunta |
|---|---|
| P1 | Situação na disciplina |
| O1 | Questão objetiva sobre a AST |
| N1 | Novidade: ligação nó ↔ token ↔ código |
| N2 | Novidade: esperado / encontrado / dica |
| G1 | Facilidade de uso |
| G2 | Contribuição para a compreensão |
| ADJ | Escala adjetiva de facilidade de uso |
| A1 | Aberta |

Para criar o formulário:


1. Abra <https://script.google.com> e clique em **Novo projeto**.
2. Cole o conteúdo de `criar_formulario.gs` e execute a função `criarFormulario`.
3. Autorize o acesso. O registro de execução mostra o link de edição e o link para responder.

As perguntas ficam em `instrumento.json`. Se mudar alguma, rode `python avaliacao/gerar_apps_script.py` e crie o
formulário de novo. **Não altere os prefixos `[ID]` dos títulos**, porque a análise depende deles.

## 3. Analisar as respostas

No Google Forms, vá em **Respostas → ⋮ → Fazer download das respostas (.csv)** e rode:

```bash
pip install pandas matplotlib scipy
python avaliacao/analisar_respostas.py respostas.csv
```

Os resultados vão para `avaliacao/resultados/formulario/`:

- `relatorio.md`
- `tabelas.tex`
- `likert.png` e `adjetivo.png`
- `respostas_abertas.md`
- os CSVs por bloco

Não publique o CSV bruto se alguma resposta aberta contiver dados pessoais.

## 4. Testes do script

```bash
python -m pytest avaliacao/tests -q
```

Os testes usam dados **sintéticos**, apenas para conferir os cálculos.
