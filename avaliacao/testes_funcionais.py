"""Testes funcionais estruturados (Etapa 5).

Executa pela API (cliente de teste do Flask) os casos documentados em
docs/casos-de-teste.md, com entradas válidas e inválidas, e grava:

    avaliacao/resultados/testes_funcionais.md   (tabela: esperado x observado)
    avaliacao/resultados/testes_funcionais.csv

Uso, na raiz do repositório:

    PYTHONPATH=backend python avaliacao/testes_funcionais.py
    # ou dentro do contêiner:
    docker compose exec -e PYTHONPATH=/app backend python /app/../avaliacao/testes_funcionais.py

Os testes unitários (pytest) continuam sendo a verificação principal; este
script gera o relatório de aprovação por grupo exigido na Etapa 5.
"""

import csv
import os
import sys
from datetime import datetime

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "backend"))

from app import app  # noqa: E402

GRUPOS = {
    "valido": "Entrada válida",
    "lexico": "Inválida: erro léxico",
    "sintatico": "Inválida: erro sintático",
    "semantico": "Inválida: erro semântico",
    "validacao": "Inválida: validação da entrada",
    "borda": "Caso de borda",
}


# ----------------------------------------------------------------- utilidades
def _filhos(no):
    return no["filhos"] if no else []


def _tipos(no):
    return [f["tipo"] for f in _filhos(no)]


def _expr(ast):
    """Lado direito da primeira atribuição."""
    return ast["filhos"][0]["filhos"][1]


def _resumo(resp, http):
    if http != 200:
        return f"HTTP {http}: {resp.get('erro')}"
    sem = resp.get("semantico") or {}
    if not resp["erros"] and sem.get("erros"):
        e = sem["erros"][0]
        return f"Erro semântico L{e['linha']}:C{e['coluna']} [{e['regra']}]"
    if resp["erros"]:
        e = resp["erros"][0]
        fase = "léxico" if not resp["lexico"]["sucesso"] else "sintático"
        txt = e.get("mensagem", "")
        return f"Erro {fase} L{e.get('linha')}:C{e.get('coluna')} — {txt}"
    return f"Sucesso; {len(resp['tokens'])} tokens; topo: {', '.join(_tipos(resp['ast'])) or '(vazio)'}"


def _erro(resp):
    return resp["erros"][0] if resp.get("erros") else {}


def _regras(resp):
    return [e["regra"] for e in (resp.get("semantico") or {}).get("erros", [])]


def _sem_ok(resp):
    return resp["semantico"]["executado"] and resp["semantico"]["sucesso"]


def _texto_erro(resp):
    e = _erro(resp)
    return " ".join(str(e.get(k, "")) for k in ("mensagem", "esperado", "encontrado", "dica"))


# ----------------------------------------------------------------- casos
# (id, grupo, entrada, resultado esperado, verificação(resp, http) -> bool)
CASOS = [
    ("CT-01", "valido", "x = 10", "AST Atribuicao(=) com Identificador e LiteralInteiro",
     lambda r, h: r["sucesso"] and r["ast"]["filhos"][0]["tipo"] == "Atribuicao"
     and _tipos(r["ast"]["filhos"][0]) == ["Identificador", "LiteralInteiro"]),
    ("CT-02", "valido", "x = 1 + 2 * 3", "'*' é filho de '+' (precedência)",
     lambda r, h: r["sucesso"] and _expr(r["ast"])["valor"] == "+"
     and _expr(r["ast"])["filhos"][1]["valor"] == "*"),
    ("CT-03", "valido", "x = (1 + 2) * 3", "'+' é filho de '*'; parênteses não viram nós",
     lambda r, h: r["sucesso"] and _expr(r["ast"])["valor"] == "*"
     and _expr(r["ast"])["filhos"][0]["valor"] == "+"),
    ("CT-04", "valido", "x = 10 - 3 - 2", "associatividade à esquerda: (10 - 3) - 2",
     lambda r, h: r["sucesso"] and _expr(r["ast"])["filhos"][0]["valor"] == "-"
     and _expr(r["ast"])["filhos"][1]["valor"] == "2"),
    ("CT-05", "valido", "x = -3.5", "OperacaoUnaria(-) com LiteralReal",
     lambda r, h: r["sucesso"] and _expr(r["ast"])["tipo"] == "OperacaoUnaria"
     and _tipos(_expr(r["ast"])) == ["LiteralReal"]),
    ("CT-06", "valido", "ok = x >= 10", "OperacaoRelacional(>=)",
     lambda r, h: r["sucesso"] and _expr(r["ast"])["tipo"] == "OperacaoRelacional"),
    ("CT-07", "valido", "if x > 0:\n    y = 1\n", "nó Se com condição e bloco",
     lambda r, h: r["sucesso"] and _tipos(r["ast"]) == ["Se"]),
    ("CT-08", "valido", "if x > 0:\n    y = 1\nelse:\n    y = 2\n", "Se com blocos então e senão",
     lambda r, h: r["sucesso"] and len(_filhos(r["ast"]["filhos"][0])) == 3),
    ("CT-09", "valido", "while i < 3:\n    i = i + 1\n", "nó Enquanto",
     lambda r, h: r["sucesso"] and _tipos(r["ast"]) == ["Enquanto"]),
    ("CT-10", "valido", "while i < 10:\n    if i == 5:\n        print(i)\n    i = i + 1\n",
     "blocos aninhados: Se e Atribuicao no corpo",
     lambda r, h: r["sucesso"] and _tipos(r["ast"]["filhos"][0]["filhos"][1]) == ["Se", "Atribuicao"]),
    ("CT-11", "valido", "def soma(a, b):\n    return a + b\n", "Funcao(soma) com parâmetros e Retorno",
     lambda r, h: r["sucesso"] and r["ast"]["filhos"][0]["tipo"] == "Funcao"
     and r["ast"]["filhos"][0]["valor"] == "soma"),
    ("CT-12", "valido",
     "def dobro(n):\n    return n * 2\ntotal = 0\ni = 1\nwhile i <= 3:\n    total = total + dobro(i)\n"
     "    i = i + 1\nif total > 10:\n    print(\"grande\")\nelse:\n    print(\"pequeno\")\n",
     "5 comandos de topo na ordem do código",
     lambda r, h: r["sucesso"] and _tipos(r["ast"]) == ["Funcao", "Atribuicao", "Atribuicao", "Enquanto", "Se"]),
    ("CT-13", "valido", "x = 1 + 2", "posição do nó '+' igual à do token '+'",
     lambda r, h: r["sucesso"] and any(
         t["lexema"] == "+" and t["linha"] == _expr(r["ast"])["linha"] and t["coluna"] == _expr(r["ast"])["coluna"]
         for t in r["tokens"])),
    ("CT-14", "valido", "x = 10\ndef dobro(x):\n    r = x * 2\n    return r\nprint(dobro(x))\n",
     "semântica sem erros; escopos global e dobro; parâmetro x sombreia o global",
     lambda r, h: _sem_ok(r) and [e["nome"] for e in r["semantico"]["escopos"]] == ["global", "dobro"]
     and any(s["nome"] == "x" and s["escopo"] == "dobro" and s["sombreia"] == "global"
             for s in r["semantico"]["tabelaSimbolos"])),
    ("CT-15", "valido", "def fat(n):\n    if n <= 1:\n        return 1\n    return n * fat(n - 1)\nprint(fat(5))\n",
     "recursão aceita; tabela com fat (função) e n (parâmetro)",
     lambda r, h: _sem_ok(r) and {(s["nome"], s["categoria"]) for s in r["semantico"]["tabelaSimbolos"]}
     == {("fat", "funcao"), ("n", "parametro")}),
    ("CT-40", "lexico", "x = 12abc", "erro léxico 'Literal numérico malformado' em L1:C5",
     lambda r, h: not r["lexico"]["sucesso"] and "malformado" in _texto_erro(r)
     and (_erro(r).get("linha"), _erro(r).get("coluna")) == (1, 5)),
    ("CT-41", "lexico", 'x = "abc', "erro léxico 'String não fechada'",
     lambda r, h: not r["lexico"]["sucesso"] and "não fechada" in _texto_erro(r)),
    ("CT-42", "lexico", "x = @\ny = 2\n", "erro léxico; parser não executado; AST nula",
     lambda r, h: not r["lexico"]["sucesso"] and r["etapas"]["sintatica"] == "nao_executada" and r["ast"] is None),
    ("CT-43", "lexico", "x = @", "Caractere não reconhecido: '@'",
     lambda r, h: "Caractere não reconhecido: '@'" in _texto_erro(r)),
    ("CT-20", "sintatico", "if x > 0", "esperado ':' ao final do if, em L1:C9",
     lambda r, h: r["lexico"]["sucesso"] and "':'" in str(_erro(r).get("esperado"))
     and (_erro(r).get("linha"), _erro(r).get("coluna")) == (1, 9)),
    ("CT-21", "sintatico", "print(1", "esperado ')'",
     lambda r, h: "')'" in str(_erro(r).get("esperado"))),
    ("CT-22", "sintatico", "x = ", "esperado operando, encontrado fim da linha",
     lambda r, h: not r["sucesso"] and r["lexico"]["sucesso"] and "fim" in str(_erro(r).get("encontrado"))),
    ("CT-23", "sintatico", "else:\n    x = 1\n", "'else' sem 'if' correspondente",
     lambda r, h: "else" in _texto_erro(r) and "if" in _texto_erro(r)),
    ("CT-24", "sintatico", "x = 1 + * 2", "encontrado '*', coluna 9",
     lambda r, h: "*" in str(_erro(r).get("encontrado")) and _erro(r).get("coluna") == 9),
    ("CT-25", "sintatico", "if = 5", "dica: palavra reservada não pode ser nome",
     lambda r, h: "reservada" in _texto_erro(r)),
    ("CT-26", "sintatico", "if x > 0:", "encontrado o fim do código",
     lambda r, h: "fim do código" in _texto_erro(r)),
    ("CT-27", "sintatico", "x = 1\n    y = 2\n", "Indentação inesperada na linha 2",
     lambda r, h: _erro(r).get("linha") == 2 and "Indentação inesperada" in _texto_erro(r)),
    ("CT-28", "sintatico", "if x:\n        y = 1\n    z = 2\n", "Indentação inconsistente na linha 3",
     lambda r, h: _erro(r).get("linha") == 3 and "inconsistente" in _texto_erro(r)),
    ("CT-29", "sintatico", "x = a < b < c", "comparações encadeadas não suportadas",
     lambda r, h: "encadeadas" in _texto_erro(r)),
    ("CT-30", "sintatico", "for i in x:\n    y = 1\n", "'for' não suportado nesta versão",
     lambda r, h: "for" in _texto_erro(r)),
    ("CT-31", "sintatico", "x = 1 +", "campos do contrato presentes e AST nula",
     lambda r, h: r["ast"] is None and all(k in _erro(r) for k in
                                           ("tipo", "linha", "coluna", "esperado", "encontrado", "mensagem", "dica"))),
    ("CT-60", "semantico", "y = x + 1", "IDENTIFICADOR_NAO_DEFINIDO em L1:C5",
     lambda r, h: _regras(r) == ["IDENTIFICADOR_NAO_DEFINIDO"]
     and (r["semantico"]["erros"][0]["linha"], r["semantico"]["erros"][0]["coluna"]) == (1, 5)),
    ("CT-61", "semantico", "def soma(a, b):\n    return a + b\nr = soma(1)\n", "NUMERO_DE_ARGUMENTOS",
     lambda r, h: _regras(r) == ["NUMERO_DE_ARGUMENTOS"]),
    ("CT-62", "semantico", "r = f(2)", "FUNCAO_NAO_DEFINIDA",
     lambda r, h: _regras(r) == ["FUNCAO_NAO_DEFINIDA"]),
    ("CT-63", "semantico", "return 1", "RETORNO_FORA_DE_FUNCAO",
     lambda r, h: _regras(r) == ["RETORNO_FORA_DE_FUNCAO"]),
    ("CT-64", "semantico", 'x = "a" + 1', "TIPOS_INCOMPATIVEIS no operador '+'",
     lambda r, h: _regras(r) == ["TIPOS_INCOMPATIVEIS"] and r["semantico"]["erros"][0]["lexema"] == "+"),
    ("CT-65", "semantico", "print(x)\nx = 1\n", "USO_ANTES_DA_ATRIBUICAO",
     lambda r, h: _regras(r) == ["USO_ANTES_DA_ATRIBUICAO"]),
    ("CT-66", "semantico", "x = 1\ndef f():\n    print(x)\n    x = 2\n", "LOCAL_USADA_ANTES_DA_ATRIBUICAO",
     lambda r, h: _regras(r) == ["LOCAL_USADA_ANTES_DA_ATRIBUICAO"]),
    ("CT-67", "semantico", "r = g(1)\ndef g(n):\n    return n\n", "FUNCAO_USADA_ANTES_DA_DEFINICAO",
     lambda r, h: _regras(r) == ["FUNCAO_USADA_ANTES_DA_DEFINICAO"]),
    ("CT-68", "semantico", "def f(a, a):\n    return a\n", "PARAMETRO_DUPLICADO",
     lambda r, h: _regras(r) == ["PARAMETRO_DUPLICADO"]),
    ("CT-69", "semantico", "x = 3\ny = x(2)\n", "NAO_E_FUNCAO",
     lambda r, h: _regras(r) == ["NAO_E_FUNCAO"]),
    ("CT-70", "semantico", "x = 10 / 0", "DIVISAO_POR_ZERO",
     lambda r, h: _regras(r) == ["DIVISAO_POR_ZERO"]),
    ("CT-71", "semantico", "y = z + 1\nw = z * 2\n", "um único erro para 'z' (sem cascata)",
     lambda r, h: _regras(r) == ["IDENTIFICADOR_NAO_DEFINIDO"]),
    ("CT-72", "semantico", "def f():\n    return 1\ndef f():\n    return 2\n",
     "aviso REDEFINICAO_DE_FUNCAO; semântica com sucesso",
     lambda r, h: _sem_ok(r) and [a["regra"] for a in r["semantico"]["avisos"]] == ["REDEFINICAO_DE_FUNCAO"]),
    ("CT-73", "sintatico", "if x > 0", "erro sintático: semântica não executada",
     lambda r, h: r["etapas"]["semantica"] == "nao_executada" and not r["semantico"]["executado"]),
    ("CT-50", "borda", "# só comentário\n# outro\n", "sucesso; Programa sem filhos",
     lambda r, h: r["sucesso"] and _filhos(r["ast"]) == []),
    ("CT-51", "borda", "print(1)", "AST com 1 comando",
     lambda r, h: r["sucesso"] and len(_filhos(r["ast"])) == 1),
    ("CT-52", "borda", "x = " + "(" * 50 + "1" + ")" * 50, "50 parênteses aninhados: AST válida",
     lambda r, h: r["sucesso"]),
    ("CT-53", "borda", "x = " + "(" * 150 + "1" + ")" * 150, "erro de limite de aninhamento (100)",
     lambda r, h: not r["sucesso"] and "100" in _texto_erro(r)),
    ("CT-54", "borda", "x = 1\r\ny = 2\r\n", "quebras \\r\\n: AST válida com 2 comandos",
     lambda r, h: r["sucesso"] and len(_filhos(r["ast"])) == 2),
    ("CT-55", "validacao", "", "HTTP 400 'O código não pode estar vazio.'",
     lambda r, h: h == 400 and "vazio" in r.get("erro", "")),
    ("CT-56", "validacao", " \t \n", "HTTP 400",
     lambda r, h: h == 400),
    ("CT-57", "validacao", "x = 1\n" * 1000, "HTTP 400 com mensagem de limite",
     lambda r, h: h == 400 and "limite" in r.get("erro", "")),
    ("CT-58", "validacao", 123, "HTTP 400 (código não textual)",
     lambda r, h: h == 400),
]


def executar():
    cliente = app.test_client()
    linhas = []
    for cid, grupo, entrada, esperado, verificar in CASOS:
        r = cliente.post("/api/analisar", json={"codigo": entrada})
        resp, http = r.get_json(), r.status_code
        try:
            ok = bool(verificar(resp, http))
        except (KeyError, IndexError, TypeError):
            ok = False
        linhas.append({
            "id": cid, "grupo": grupo, "entrada": entrada if isinstance(entrada, str) else repr(entrada),
            "esperado": esperado, "observado": _resumo(resp, http), "status": "aprovado" if ok else "reprovado",
        })
    # CT-59: corpo sem JSON (não passa pelo formato acima)
    r = cliente.post("/api/analisar", data="x = 1", content_type="text/plain")
    linhas.append({"id": "CT-59", "grupo": "validacao", "entrada": "(corpo text/plain)",
                   "esperado": "HTTP 400", "observado": f"HTTP {r.status_code}",
                   "status": "aprovado" if r.status_code == 400 else "reprovado"})
    return linhas


def _md_cel(txt):
    txt = str(txt).replace("\r", "\\r").replace("\n", "↵").replace("|", "\\|")
    return txt if len(txt) <= 70 else txt[:67] + "..."


def gravar(linhas, pasta):
    os.makedirs(pasta, exist_ok=True)
    with open(os.path.join(pasta, "testes_funcionais.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(linhas[0]))
        w.writeheader()
        w.writerows(linhas)

    md = ["# Resultado dos testes funcionais (Etapa 5)", "",
          f"Gerado por `avaliacao/testes_funcionais.py` em {datetime.now():%d/%m/%Y %H:%M}.", "",
          "## Resumo por grupo", "", "| Grupo | Casos | Aprovados | Taxa |", "|---|---|---|---|"]
    total = aprov = 0
    for g, nome in GRUPOS.items():
        casos = [l for l in linhas if l["grupo"] == g]
        a = sum(l["status"] == "aprovado" for l in casos)
        total, aprov = total + len(casos), aprov + a
        md.append(f"| {nome} | {len(casos)} | {a} | {100 * a / len(casos):.0f}% |")
    md.append(f"| **Total** | **{total}** | **{aprov}** | **{100 * aprov / total:.0f}%** |")
    md += ["", "## Casos", "", "| ID | Grupo | Entrada | Esperado | Observado | Status |", "|---|---|---|---|---|---|"]
    for l in linhas:
        md.append(f"| {l['id']} | {GRUPOS[l['grupo']]} | `{_md_cel(l['entrada'])}` | {_md_cel(l['esperado'])} | "
                  f"{_md_cel(l['observado'])} | {l['status']} |")
    md.append("")
    with open(os.path.join(pasta, "testes_funcionais.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md))
    return total, aprov


if __name__ == "__main__":
    linhas = executar()
    total, aprov = gravar(linhas, os.path.join(AQUI, "resultados"))
    for l in linhas:
        if l["status"] != "aprovado":
            print(f"REPROVADO {l['id']}: esperado {l['esperado']!r}; observado {l['observado']!r}")
    print(f"{aprov}/{total} casos aprovados")
    sys.exit(0 if aprov == total else 1)
