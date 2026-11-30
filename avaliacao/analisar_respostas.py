"""Análise das respostas do formulário de avaliação por pares (Etapa 5).

Lê o CSV exportado do Google Forms (Respostas > ⋮ > Fazer download das
respostas .csv) e gera, em avaliacao/resultados/formulario/:

    relatorio.md          resumo com as três camadas exigidas na Etapa 5:
                          FATOS observados, PERCEPÇÕES relatadas e espaço para
                          INTERPRETAÇÕES (escritas pelo autor, não pelo script)
    likert_itens.csv, adjetivo.csv, objetivas.csv, perfil.csv
    respostas_abertas.md  respostas abertas, para codificação temática
    likert.png, adjetivo.png
    tabelas.tex           tabelas prontas para o LaTeX

As colunas são reconhecidas pelo prefixo "[ID]" do título de cada pergunta
(ex.: "[N1] A ligação entre..."), definido em instrumento.json. Por isso, não
altere esses prefixos no formulário.

Uso:
    python avaliacao/analisar_respostas.py respostas.csv
"""

import argparse
import json
import math
import os
import re
import sys
from statistics import mean, median

import pandas as pd

AQUI = os.path.dirname(os.path.abspath(__file__))
PREFIXO = re.compile(r"^\s*\[([A-Z][A-Z0-9]*)\]")

# Médias de SUS por adjetivo relatadas por Bangor, Kortum e Miller (2009).
# Servem só de referência para a leitura; o adjetivo não é convertido em escore.
BANGOR_MEDIAS = {
    "Pior imaginável": 12.5, "Horrível": 20.3, "Ruim": 35.7, "Razoável": 50.9,
    "Boa": 71.4, "Excelente": 85.5, "Melhor imaginável": 90.9,
}
# Critério definido antes da coleta (docs/protocolo-avaliacao.md).
ADJ_LIMIAR = "Boa"


def carregar_instrumento(caminho=os.path.join(AQUI, "instrumento.json")):
    with open(caminho, encoding="utf-8") as f:
        return json.load(f)


def itens_escala(inst):
    return inst.get("novidade", []) + inst.get("gerais", [])


# ---------------------------------------------------------------- leitura
def ler_respostas(caminho_csv, inst):
    """Lê o CSV e renomeia as colunas para os IDs ([N1] -> N1).

    Retorna (dados, total_bruto, excluidos_sem_consentimento).
    """
    df = pd.read_csv(caminho_csv, dtype=str, keep_default_na=False)
    mapa = {c: PREFIXO.match(c).group(1) for c in df.columns if PREFIXO.match(c)}
    df = df.rename(columns=mapa)[list(mapa.values())]
    total = len(df)
    tcle = inst["consentimento"]
    if tcle["id"] in df.columns:
        df = df[df[tcle["id"]].str.strip() == tcle["aceite"]]
    df = df.reset_index(drop=True)
    return df, total, total - len(df)


def _num(valor):
    try:
        return int(float(str(valor).strip().replace(",", ".")))
    except ValueError:
        return None


# ---------------------------------------------------------------- análises
def analisar_likert(df, itens, inst):
    esc = inst["escala_concordancia"]
    niveis = list(range(esc["min"], esc["max"] + 1))
    linhas = []
    for it in itens:
        if it["id"] not in df.columns:
            continue
        v = [x for x in map(_num, df[it["id"]]) if x is not None]
        linha = {"id": it["id"], "pergunta": PREFIXO.sub("", it["titulo"]).strip(), "n": len(v)}
        for k in niveis:
            linha[f"n{k}"] = v.count(k)
        if v:
            s = pd.Series(v)
            linha.update(mediana=median(v), q1=float(s.quantile(0.25)), q3=float(s.quantile(0.75)), media=mean(v),
                         concordam_pct=100 * sum(x >= 4 for x in v) / len(v),
                         discordam_pct=100 * sum(x <= 2 for x in v) / len(v))
        linhas.append(linha)
    return pd.DataFrame(linhas)


def analisar_adjetivo(df, inst):
    adj = inst["adjetivo"]
    opcoes = adj["opcoes"]
    if adj["id"] not in df.columns:
        return pd.DataFrame(), {"n": 0}
    col = df[adj["id"]].str.strip()
    col = col[col.isin(opcoes)]
    tab = pd.DataFrame({"adjetivo": opcoes, "n": [int((col == o).sum()) for o in opcoes],
                        "media_sus_bangor": [BANGOR_MEDIAS[o] for o in opcoes]})
    n = len(col)
    resumo = {"n": n}
    if n:
        ordem = {o: i for i, o in enumerate(opcoes)}
        cod = sorted(ordem[x] for x in col)
        if n % 2 or cod[n // 2 - 1] == cod[n // 2]:
            resumo["mediana"] = opcoes[cod[n // 2]]
        else:
            resumo["mediana"] = f"entre {opcoes[cod[n // 2 - 1]]} e {opcoes[cod[n // 2]]}"
        acima = sum(c >= ordem[ADJ_LIMIAR] for c in cod)
        resumo["acima_limiar"] = acima
        resumo["acima_limiar_pct"] = 100 * acima / n
    return tab, resumo


def analisar_objetivas(df, inst):
    linhas = []
    for q in inst.get("objetivas", []):
        if q["id"] not in df.columns:
            continue
        col = df[q["id"]].str.strip()
        resp = col[col != ""]
        acertos = int((resp == q["correta"].strip()).sum())
        linhas.append({"id": q["id"], "n": len(resp), "acertos": acertos,
                       "nao_sei": int((resp == "Não sei").sum()),
                       "acerto_pct": 100 * acertos / len(resp) if len(resp) else None})
    return pd.DataFrame(linhas)


def analisar_perfil(df, inst):
    linhas = []
    for p in inst.get("perfil", []):
        if p["id"] in df.columns:
            col = df[p["id"]].str.strip()
            for o in p["opcoes"]:
                linhas.append({"id": p["id"], "opcao": o, "n": int((col == o).sum())})
    return pd.DataFrame(linhas)


# ---------------------------------------------------------------- gráficos
# Escala divergente (vermelho = discordância, cinza = neutro, azul = concordância).
CORES_LIKERT = ["#c43b3c", "#f19b9b", "#cfcfcf", "#84b9f3", "#1b64be"]
ROTULOS_LIKERT = ["1 Discordo totalmente", "2", "3", "4", "5 Concordo totalmente"]


def _plt():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    return plt


def _limpar_eixos(ax):
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.grid(axis="x", color="#e5e5e5", linewidth=0.6)
    ax.set_axisbelow(True)


def grafico_likert(tab, caminho, titulo):
    if tab.empty or not (tab["n"] > 0).any():
        return
    plt = _plt()
    tab = tab[tab["n"] > 0].iloc[::-1]
    fig, ax = plt.subplots(figsize=(8, 0.5 * len(tab) + 1.6))
    for i, (_, row) in enumerate(tab.iterrows()):
        props = [row[f"n{k}"] / row["n"] * 100 for k in range(1, 6)]
        inicio = -(props[0] + props[1] + props[2] / 2)  # neutro centralizado em zero
        for k, p in enumerate(props):
            ax.barh(row["id"], p, left=inicio, color=CORES_LIKERT[k], edgecolor="white", linewidth=1.5,
                    label=ROTULOS_LIKERT[k] if i == 0 else None)
            inicio += p
    ax.axvline(0, color="#666666", linewidth=0.8)
    ax.set_xlim(-100, 100)
    ax.set_xlabel("% das respostas (neutro centralizado em 0)")
    ax.set_title(titulo, loc="left", fontsize=11)
    _limpar_eixos(ax)
    ax.legend(ncol=5, fontsize=7, loc="upper center", bbox_to_anchor=(0.5, -0.32), frameon=False)
    fig.tight_layout()
    fig.savefig(caminho, dpi=200)
    plt.close(fig)


def grafico_adjetivo(tab, caminho):
    if tab.empty or tab["n"].sum() == 0:
        return
    plt = _plt()
    fig, ax = plt.subplots(figsize=(8, 3.2))
    t = tab.iloc[::-1]
    ax.barh(t["adjetivo"], t["n"], color="#257de0", height=0.6)
    for y, n in zip(t["adjetivo"], t["n"]):
        if n:
            ax.text(n + 0.1, y, str(n), va="center", fontsize=8, color="#191919")
    ax.set_xlim(0, t["n"].max() * 1.12 + 0.3)
    ax.set_xlabel("Número de participantes")
    ax.set_title(f"Facilidade de uso — escala adjetiva (n = {int(tab['n'].sum())})", loc="left", fontsize=11)
    ax.xaxis.get_major_locator().set_params(integer=True)
    _limpar_eixos(ax)
    fig.tight_layout()
    fig.savefig(caminho, dpi=200)
    plt.close(fig)


# ---------------------------------------------------------------- relatório
def _f(x, casas=1):
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "—"
    return f"{x:.{casas}f}".replace(".", ",")


def _md_tabela(df, colunas, nomes):
    linhas = ["| " + " | ".join(nomes) + " |", "|" + "---|" * len(nomes)]
    for _, r in df.iterrows():
        linhas.append("| " + " | ".join(_f(r.get(c)) if isinstance(r.get(c), float) else str(r.get(c))
                                        for c in colunas) + " |")
    return "\n".join(linhas)


def tabela_tex_likert(tab, legenda, rotulo):
    if tab.empty:
        return ""
    linhas = ["\\begin{table}[H]", "\\centering", f"\\caption{{{legenda}}}\\label{{{rotulo}}}", "\\small",
              "\\begin{tabular}{l r r r r r r r r}", "\\toprule",
              "\\textbf{Item} & \\textbf{n} & \\textbf{1} & \\textbf{2} & \\textbf{3} & \\textbf{4} & \\textbf{5} & "
              "\\textbf{Mediana (IIQ)} & \\textbf{\\% 4--5} \\\\", "\\midrule"]
    for _, r in tab.iterrows():
        if r["n"]:
            linhas.append(f"{r['id']} & {r['n']} & {r['n1']} & {r['n2']} & {r['n3']} & {r['n4']} & {r['n5']} & "
                          f"{_f(r['mediana'])} ({_f(r['q1'])}--{_f(r['q3'])}) & {_f(r['concordam_pct'], 0)} \\\\")
    linhas += ["\\bottomrule", "\\end{tabular}", "\\end{table}", ""]
    return "\n".join(linhas)


def gerar(caminho_csv, pasta_saida, inst=None):
    inst = inst or carregar_instrumento()
    os.makedirs(pasta_saida, exist_ok=True)
    df, total, excluidos = ler_respostas(caminho_csv, inst)
    n = len(df)

    likert = analisar_likert(df, itens_escala(inst), inst)
    adj_tab, adj = analisar_adjetivo(df, inst)
    objetivas = analisar_objetivas(df, inst)
    perfil = analisar_perfil(df, inst)

    likert.to_csv(os.path.join(pasta_saida, "likert_itens.csv"), index=False)
    adj_tab.to_csv(os.path.join(pasta_saida, "adjetivo.csv"), index=False)
    objetivas.to_csv(os.path.join(pasta_saida, "objetivas.csv"), index=False)
    perfil.to_csv(os.path.join(pasta_saida, "perfil.csv"), index=False)
    grafico_likert(likert, os.path.join(pasta_saida, "likert.png"), "Respostas às afirmações (N1, N2, G1, G2)")
    grafico_adjetivo(adj_tab, os.path.join(pasta_saida, "adjetivo.png"))

    abertas = ["# Respostas abertas (para codificação temática)", "",
               "Classifique cada resposta e atribua códigos conforme docs/protocolo-avaliacao.md (seção 8). "
               "Os rótulos R01, R02... seguem a ordem do CSV e não identificam ninguém.", ""]
    for q in inst.get("abertas", []):
        abertas += [f"## {q['titulo']}", ""]
        if q["id"] in df.columns:
            abertas += [f"- **R{i + 1:02d}:** {str(t).strip()}" for i, t in df[q["id"]].items() if str(t).strip()]
        abertas.append("")
    with open(os.path.join(pasta_saida, "respostas_abertas.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(abertas))

    r = ["# Resultados do formulário de avaliação por pares", "",
         f"Arquivo analisado: `{os.path.basename(caminho_csv)}`. Gerado por `avaliacao/analisar_respostas.py`.", "",
         "> O relatório separa **fatos observados** (acerto verificável), **percepções relatadas** (escalas e "
         "respostas abertas) e deixa a **interpretação** para o autor, fundamentada nos artigos do protocolo.", "",
         "## 1. Participação", "",
         f"- Respostas recebidas: {total}; excluídas por não consentirem: {excluidos}; analisadas: **{n}**."]
    if not perfil.empty:
        r.append("- Situação na disciplina (P1): "
                 + "; ".join(f"{o}: {k}" for o, k in zip(perfil["opcao"], perfil["n"])))
    r += ["", "## 2. Fatos observados", "", "### Questão objetiva", ""]
    r.append(_md_tabela(objetivas, ["id", "n", "acertos", "nao_sei", "acerto_pct"],
                        ["Questão", "Respostas", "Acertos", "\"Não sei\"", "% de acerto"])
             if not objetivas.empty else "Sem dados.")
    r += ["", "Testes funcionais: ver `avaliacao/resultados/testes_funcionais.md`. Nas sessões presenciais, a "
          "conclusão das tarefas vem da ficha do observador (protocolo, Anexo B).", "",
          "## 3. Percepções relatadas", "", "### Afirmações em escala de 1 a 5", "",
          "A mediana e o intervalo interquartil são as medidas principais (escala ordinal); a média é complementar.",
          ""]
    cols = ["id", "n", "n1", "n2", "n3", "n4", "n5", "mediana", "q1", "q3", "media", "concordam_pct"]
    r.append(_md_tabela(likert, cols, ["Item", "n", "1", "2", "3", "4", "5", "Mediana", "Q1", "Q3", "Média", "% 4–5"])
             if not likert.empty else "Sem dados.")
    r += ["", "### Facilidade de uso (escala adjetiva de Bangor et al., 2009)", ""]
    if adj["n"]:
        r += ["; ".join(f"{a}: {k}" for a, k in zip(adj_tab["adjetivo"], adj_tab["n"])) + ".", "",
              f"- Mediana: {adj['mediana']}.",
              f"- \"{ADJ_LIMIAR}\" ou melhor: {adj['acima_limiar']} de {adj['n']} "
              f"({_f(adj['acima_limiar_pct'], 0)}%).",
              "- Referência para leitura (não é conversão): média de SUS associada a cada adjetivo em Bangor et al. "
              "(2009): " + "; ".join(f"{a} {_f(m)}" for a, m in BANGOR_MEDIAS.items()) + "."]
    else:
        r.append("Sem dados.")
    r += ["", "### Respostas abertas", "", "Ver `respostas_abertas.md` e a codificação feita pelo autor.", "",
          "## 4. Interpretação (a escrever pelo autor)", "",
          "- Ligue cada interpretação a um dado das seções 2 e 3 e a um artigo do protocolo.",
          "- Compare com os critérios definidos antes da coleta; não generalize além da amostra.", ""]
    with open(os.path.join(pasta_saida, "relatorio.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(r))

    with open(os.path.join(pasta_saida, "tabelas.tex"), "w", encoding="utf-8") as f:
        f.write("% Gerado por avaliacao/analisar_respostas.py\n")
        f.write(tabela_tex_likert(likert, "Respostas às afirmações do formulário.", "tab:res-likert"))
    return {"n": n, "total": total, "excluidos": excluidos, "adjetivo": adj}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("csv", help="CSV exportado do Google Forms")
    ap.add_argument("--saida", default=os.path.join(AQUI, "resultados", "formulario"))
    a = ap.parse_args(argv)
    res = gerar(a.csv, a.saida)
    print(f"Analisadas {res['n']} respostas (de {res['total']}; {res['excluidos']} sem consentimento).")
    print(f"Relatório: {os.path.join(a.saida, 'relatorio.md')}")


if __name__ == "__main__":
    sys.exit(main())
