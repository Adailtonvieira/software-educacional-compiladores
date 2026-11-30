"""Análise das respostas do formulário de avaliação por pares (Etapa 5).

Lê o CSV exportado do Google Forms (Respostas > ⋮ > Fazer download das
respostas .csv) e gera, em avaliacao/resultados/formulario/:

    relatorio.md          resumo com as três camadas exigidas na Etapa 5:
                          FATOS observados, PERCEPÇÕES relatadas e espaço para
                          INTERPRETAÇÕES (escritas pelo autor, não pelo script)
    sus_por_participante.csv, likert_itens.csv, tarefas.csv, objetivas.csv
    respostas_abertas.md  respostas abertas agrupadas, para codificação temática
    sus.png, likert.png   gráficos para o artigo
    tabelas.tex           tabelas prontas para o LaTeX

As colunas são reconhecidas pelo prefixo "[ID]" do título de cada pergunta
(ex.: "[SUS3] Eu achei esse sistema fácil de usar."), definido em
instrumento.json. Por isso, não altere esses prefixos no formulário.

Uso:
    python avaliacao/analisar_respostas.py respostas.csv
"""

import argparse
import json
import math
import os
import re
import sys
from statistics import mean, median, stdev

import pandas as pd

AQUI = os.path.dirname(os.path.abspath(__file__))
PREFIXO = re.compile(r"^\s*\[([A-Z][A-Z0-9]*)\]")
NAO_SE_APLICA = "Não se aplica"

# Médias de SUS por adjetivo relatadas por Bangor, Kortum e Miller (2009, Tabela 3).
# Usadas só como referência na interpretação, nunca para "converter" escores.
BANGOR_MEDIAS = {
    "Pior imaginável": 12.5, "Horrível": 20.3, "Ruim": 35.7, "Razoável": 50.9,
    "Boa": 71.4, "Excelente": 85.5, "Melhor imaginável": 90.9,
}
# Média de referência de 68 pontos, adotada por Silva et al. (2024) com base em Sauro (2011).
SUS_REFERENCIA = 68


def carregar_instrumento(caminho=os.path.join(AQUI, "instrumento.json")):
    with open(caminho, encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------- leitura
def ler_respostas(caminho_csv, inst):
    """Lê o CSV e renomeia as colunas para os IDs ([SUS1] -> SUS1).

    Retorna (dados, total_bruto, excluidos_sem_consentimento).
    """
    df = pd.read_csv(caminho_csv, dtype=str, keep_default_na=False)
    mapa = {}
    for col in df.columns:
        m = PREFIXO.match(col)
        if m:
            mapa[col] = m.group(1)
    df = df.rename(columns=mapa)
    df = df[[c for c in df.columns if c in mapa.values()]]
    total = len(df)
    tcle = inst["consentimento"]
    if tcle["id"] in df.columns:
        df = df[df[tcle["id"]].str.strip() == tcle["aceite"]]
    df = df.reset_index(drop=True)
    return df, total, total - len(df)


def _num(valor):
    valor = str(valor).strip()
    if valor == "" or valor == NAO_SE_APLICA:
        return None
    try:
        return int(float(valor.replace(",", ".")))
    except ValueError:
        return None


# ---------------------------------------------------------------- SUS
def escore_sus(respostas):
    """Escore SUS de um participante (Brooke, 1996).

    respostas: lista com as 10 notas (1 a 5) na ordem SUS1..SUS10.
    Itens ímpares: nota - 1; itens pares: 5 - nota; soma x 2,5.
    Retorna None se faltar algum item (o escore não é calculado com itens em branco).
    """
    if len(respostas) != 10 or any(r is None for r in respostas):
        return None
    if any(not 1 <= r <= 5 for r in respostas):
        raise ValueError(f"Nota SUS fora da escala 1-5: {respostas}")
    soma = sum((r - 1) if i % 2 == 0 else (5 - r) for i, r in enumerate(respostas))
    return soma * 2.5


def descritivas(valores):
    v = [x for x in valores if x is not None]
    n = len(v)
    if n == 0:
        return {"n": 0}
    d = {"n": n, "media": mean(v), "mediana": median(v), "min": min(v), "max": max(v)}
    d["dp"] = stdev(v) if n > 1 else None
    s = pd.Series(v)
    d["q1"], d["q3"] = float(s.quantile(0.25)), float(s.quantile(0.75))
    if n > 1:
        from scipy import stats
        t = stats.t.ppf(0.975, n - 1)
        meia = t * d["dp"] / math.sqrt(n)
        d["ic95"] = (d["media"] - meia, d["media"] + meia)
    return d


def analisar_sus(df, inst):
    ids = [i["id"] for i in inst["sus"]]
    if not all(i in df.columns for i in ids):
        return pd.DataFrame(), {"n": 0}
    linhas = []
    for idx, row in df.iterrows():
        notas = [_num(row[i]) for i in ids]
        linhas.append({"participante": f"R{idx + 1:02d}", "sus": escore_sus(notas),
                       "adjetivo": row.get(inst["adjetivo"]["id"], "")})
    tab = pd.DataFrame(linhas)
    return tab, descritivas(tab["sus"].tolist())


# ---------------------------------------------------------------- Likert
def analisar_likert(df, itens, inst):
    esc = inst["escala_concordancia"]
    niveis = list(range(esc["min"], esc["max"] + 1))
    linhas = []
    for it in itens:
        if it["id"] not in df.columns:
            continue
        brutos = df[it["id"]].tolist()
        nsa = sum(str(b).strip() == NAO_SE_APLICA for b in brutos)
        v = [x for x in map(_num, brutos) if x is not None]
        d = descritivas(v)
        linha = {"id": it["id"], "pergunta": PREFIXO.sub("", it["titulo"]).strip(), "n": d["n"], "nao_se_aplica": nsa}
        for k in niveis:
            linha[f"n{k}"] = v.count(k)
        if v:
            linha.update(mediana=d["mediana"], q1=d["q1"], q3=d["q3"], media=d["media"],
                         concordam_pct=100 * sum(x >= 4 for x in v) / len(v),
                         discordam_pct=100 * sum(x <= 2 for x in v) / len(v))
        linhas.append(linha)
    return pd.DataFrame(linhas)


# ---------------------------------------------------------------- tarefas e objetivas
def analisar_categoricas(df, itens, opcoes):
    linhas = []
    for it in itens:
        if it["id"] not in df.columns:
            continue
        col = df[it["id"]].str.strip()
        linha = {"id": it["id"], "pergunta": PREFIXO.sub("", it["titulo"]).strip()}
        for o in opcoes:
            linha[o] = int((col == o).sum())
        linha["em_branco"] = int((col == "").sum())
        linhas.append(linha)
    return pd.DataFrame(linhas)


def analisar_objetivas(df, inst):
    linhas = []
    for q in inst["objetivas"]:
        if q["id"] not in df.columns:
            continue
        col = df[q["id"]].str.strip()
        respondidas = col[col != ""]
        acertos = int((respondidas == q["correta"].strip()).sum())
        linhas.append({"id": q["id"], "n": len(respondidas), "acertos": acertos,
                       "nao_sei": int((respondidas == "Não sei").sum()),
                       "acerto_pct": 100 * acertos / len(respondidas) if len(respondidas) else None})
    return pd.DataFrame(linhas)


# ---------------------------------------------------------------- gráficos
# Escala divergente (vermelho = discordância, cinza = neutro, azul = concordância).
CORES_LIKERT = ["#c43b3c", "#f19b9b", "#cfcfcf", "#84b9f3", "#1b64be"]
ROTULOS_LIKERT = ["1 Discordo totalmente", "2", "3", "4", "5 Concordo totalmente"]


def grafico_likert(tab, caminho, titulo):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    if tab.empty:
        return
    tab = tab[tab["n"] > 0].iloc[::-1]
    fig, ax = plt.subplots(figsize=(8, 0.45 * len(tab) + 1.4))
    for _, row in tab.iterrows():
        n = row["n"]
        props = [row[f"n{k}"] / n * 100 for k in range(1, 6)]
        # centraliza o neutro em zero
        inicio = -(props[0] + props[1] + props[2] / 2)
        for k, p in enumerate(props):
            ax.barh(row["id"], p, left=inicio, color=CORES_LIKERT[k], edgecolor="white", linewidth=1.5,
                    label=ROTULOS_LIKERT[k] if _ == tab.index[0] else None)
            inicio += p
    ax.axvline(0, color="#666666", linewidth=0.8)
    ax.set_xlim(-100, 100)
    ax.set_xlabel("% das respostas (neutro centralizado em 0)")
    ax.set_title(titulo, loc="left", fontsize=11)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.grid(axis="x", color="#e5e5e5", linewidth=0.6)
    ax.set_axisbelow(True)
    ax.legend(ncol=5, fontsize=7, loc="upper center", bbox_to_anchor=(0.5, -0.18 if len(tab) > 4 else -0.35),
              frameon=False)
    fig.tight_layout()
    fig.savefig(caminho, dpi=200)
    plt.close(fig)


def grafico_sus(tab, caminho):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    v = tab["sus"].dropna().tolist() if not tab.empty else []
    if not v:
        return
    fig, ax = plt.subplots(figsize=(8, 2.2))
    horiz = {"orientation": "horizontal"} if tuple(map(int, matplotlib.__version__.split(".")[:2])) >= (3, 10) \
        else {"vert": False}
    ax.boxplot(v, widths=0.5, **horiz,
               medianprops={"color": "#1b64be", "linewidth": 2},
               boxprops={"color": "#666666"}, whiskerprops={"color": "#666666"}, capprops={"color": "#666666"},
               flierprops={"marker": ""})
    import random
    rnd = random.Random(0)
    ax.scatter(v, [1 + rnd.uniform(-0.12, 0.12) for _ in v], s=40, color="#257de0", edgecolor="white",
               linewidth=1.5, zorder=3, clip_on=False)
    ax.scatter([mean(v)], [1], marker="D", s=50, color="#191919", edgecolor="white", zorder=4)
    ax.axvline(SUS_REFERENCIA, color="#666666", linestyle="--", linewidth=1)
    ax.text(SUS_REFERENCIA + 1, 1.38, f"referência {SUS_REFERENCIA}", fontsize=8, color="#666666")
    ax.set_xlim(-2, 102)
    ax.set_yticks([])
    ax.set_xlabel("Escore SUS (0–100)  ·  ◆ média, linha azul = mediana")
    ax.set_title(f"Escore SUS por participante (n = {len(v)})", loc="left", fontsize=11)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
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
        cel = []
        for c in colunas:
            v = r.get(c)
            cel.append(_f(v) if isinstance(v, float) else str(v))
        linhas.append("| " + " | ".join(cel) + " |")
    return "\n".join(linhas)


def _tex_escape(s):
    return (str(s).replace("\\", "\\textbackslash{}").replace("&", "\\&").replace("%", "\\%")
            .replace("_", "\\_").replace("#", "\\#").replace("$", "\\$"))


def tabela_tex_likert(tab, legenda, rotulo):
    if tab.empty:
        return ""
    linhas = ["\\begin{table}[H]", "\\centering", f"\\caption{{{legenda}}}\\label{{{rotulo}}}", "\\small",
              "\\begin{tabular}{l r r r r r r r r}", "\\toprule",
              "\\textbf{Item} & \\textbf{n} & \\textbf{1} & \\textbf{2} & \\textbf{3} & \\textbf{4} & \\textbf{5} & "
              "\\textbf{Mediana (IIQ)} & \\textbf{\\% 4--5} \\\\", "\\midrule"]
    for _, r in tab.iterrows():
        if r["n"] == 0:
            continue
        linhas.append(f"{r['id']} & {r['n']} & {r['n1']} & {r['n2']} & {r['n3']} & {r['n4']} & {r['n5']} & "
                      f"{_f(r['mediana'])} ({_f(r['q1'])}--{_f(r['q3'])}) & {_f(r['concordam_pct'], 0)} \\\\")
    linhas += ["\\bottomrule", "\\end{tabular}", "\\end{table}", ""]
    return "\n".join(linhas)


def gerar(caminho_csv, pasta_saida, inst=None):
    inst = inst or carregar_instrumento()
    os.makedirs(pasta_saida, exist_ok=True)
    df, total, excluidos = ler_respostas(caminho_csv, inst)
    n = len(df)

    sus_tab, sus_d = analisar_sus(df, inst)
    lik_nov = analisar_likert(df, inst["novidade"], inst)
    lik_ger = analisar_likert(df, inst["gerais"], inst)
    tarefas = analisar_categoricas(df, inst["tarefas"]["itens"], inst["tarefas"]["opcoes"])
    objetivas = analisar_objetivas(df, inst)
    perfil = {p["id"]: df[p["id"]].value_counts().to_dict() for p in inst["perfil"] if p["id"] in df.columns}
    comp = inst["comparativa"]
    comparativa = df[comp["id"]].value_counts().to_dict() if comp["id"] in df.columns else {}
    adj = df[inst["adjetivo"]["id"]].value_counts().to_dict() if inst["adjetivo"]["id"] in df.columns else {}

    # arquivos tabulares
    sus_tab.to_csv(os.path.join(pasta_saida, "sus_por_participante.csv"), index=False)
    pd.concat([lik_nov.assign(bloco="novidade"), lik_ger.assign(bloco="geral")]).to_csv(
        os.path.join(pasta_saida, "likert_itens.csv"), index=False)
    tarefas.to_csv(os.path.join(pasta_saida, "tarefas.csv"), index=False)
    objetivas.to_csv(os.path.join(pasta_saida, "objetivas.csv"), index=False)

    grafico_sus(sus_tab, os.path.join(pasta_saida, "sus.png"))
    grafico_likert(lik_nov, os.path.join(pasta_saida, "likert_novidade.png"),
                   "Perguntas sobre a novidade (N1, D1–D7, IA1)")
    grafico_likert(lik_ger, os.path.join(pasta_saida, "likert_geral.png"), "Objetivos educacionais (G1–G8)")

    # spearman SUS x adjetivo (apenas descritivo; amostra pequena)
    rho_txt = "não calculado (menos de 5 pares completos)"
    if not sus_tab.empty:
        ordem = {a: i + 1 for i, a in enumerate(inst["adjetivo"]["opcoes"])}
        pares = [(s, ordem.get(str(a).strip())) for s, a in zip(sus_tab["sus"], sus_tab["adjetivo"])]
        pares = [(s, a) for s, a in pares if s is not None and not pd.isna(s) and a]
        if len(pares) >= 5:
            from scipy import stats
            rho, p = stats.spearmanr([p[0] for p in pares], [p[1] for p in pares])
            rho_txt = f"ρ de Spearman = {_f(rho, 2)} (p = {_f(p, 3)}, n = {len(pares)})"

    # respostas abertas
    abertas = ["# Respostas abertas (para codificação temática)", "",
               "Copie cada trecho para a planilha de códigos (ver docs/protocolo-avaliacao.md, seção 8). "
               "Os identificadores R01, R02... não permitem identificar o participante.", ""]
    for q in [inst["tarefas"]["aberta"]] + inst["abertas"]:
        abertas.append(f"## {q['titulo']}")
        abertas.append("")
        if q["id"] in df.columns:
            for idx, txt in df[q["id"]].items():
                if str(txt).strip():
                    abertas.append(f"- **R{idx + 1:02d}:** {str(txt).strip()}")
        abertas.append("")
    with open(os.path.join(pasta_saida, "respostas_abertas.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(abertas))

    # relatório
    r = ["# Resultados do formulário de avaliação por pares", "",
         f"Arquivo analisado: `{os.path.basename(caminho_csv)}`. Gerado por `avaliacao/analisar_respostas.py`.", "",
         "> Este relatório separa **fatos observados** (dados de execução e acertos verificáveis), "
         "**percepções relatadas** (escalas e respostas abertas) e deixa a seção de **interpretação** "
         "para o autor, que deve fundamentá-la nos artigos do protocolo.", "",
         "## 1. Participação", "",
         f"- Respostas recebidas: {total}; excluídas por não consentirem: {excluidos}; analisadas: **{n}**.", ""]
    for pid, cont in perfil.items():
        r.append(f"- {pid}: " + "; ".join(f"{k or '(em branco)'}: {v}" for k, v in cont.items()))
    r += ["", "## 2. Fatos observados", "",
          "### 2.1 Questões objetivas (acerto verificável na ferramenta)", ""]
    r.append(_md_tabela(objetivas, ["id", "n", "acertos", "nao_sei", "acerto_pct"],
                        ["Questão", "Respostas", "Acertos", "\"Não sei\"", "% de acerto"]) if not objetivas.empty
             else "Sem dados.")
    r += ["", "### 2.2 Conclusão das tarefas", "",
          "Autorrelato no formulário. Nas sessões presenciais, conferir com a ficha do observador "
          "(`docs/protocolo-avaliacao.md`, Anexo B); apenas os dados da ficha contam como observação direta.", ""]
    ops = inst["tarefas"]["opcoes"]
    r.append(_md_tabela(tarefas, ["id"] + ops + ["em_branco"], ["Tarefa"] + ops + ["Em branco"])
             if not tarefas.empty else "Sem dados.")
    r += ["", "Testes funcionais: ver `avaliacao/resultados/testes_funcionais.md`.", "",
          "## 3. Percepções relatadas", "", "### 3.1 Usabilidade (SUS)", ""]
    if sus_d.get("n"):
        ic = sus_d.get("ic95")
        r += [f"- Escores calculados: {sus_d['n']} (respostas com algum item em branco não recebem escore).",
              f"- Média {_f(sus_d['media'])}; DP {_f(sus_d.get('dp'))}; mediana {_f(sus_d['mediana'])}; "
              f"IIQ {_f(sus_d['q1'])}–{_f(sus_d['q3'])}; mínimo {_f(sus_d['min'])}; máximo {_f(sus_d['max'])}.",
              f"- IC 95% da média (t de Student): {_f(ic[0])}–{_f(ic[1])}." if ic else "- IC 95%: n insuficiente.",
              f"- Participantes com escore ≥ {SUS_REFERENCIA}: "
              f"{int((sus_tab['sus'].dropna() >= SUS_REFERENCIA).sum())} de {sus_d['n']}.",
              f"- Escala adjetiva (Bangor et al., 2009): "
              + ("; ".join(f"{a}: {adj.get(a, 0)}" for a in inst["adjetivo"]["opcoes"]) if adj else "sem dados") + ".",
              f"- Relação SUS × adjetivo: {rho_txt}.", "",
              "Referência para leitura (não é conversão): médias de SUS por adjetivo em Bangor et al. (2009) — "
              + "; ".join(f"{a} {_f(m)}" for a, m in BANGOR_MEDIAS.items()) + ".", ""]
    else:
        r += ["Sem respostas SUS completas.", ""]
    r += ["### 3.2 Perguntas sobre a novidade", "",
          "Mediana e intervalo interquartil são as medidas principais (escala ordinal); a média aparece só como "
          "complemento, como pede o enunciado.", ""]
    cols = ["id", "n", "nao_se_aplica", "n1", "n2", "n3", "n4", "n5", "mediana", "q1", "q3", "media", "concordam_pct"]
    nomes = ["Item", "n", "N/A", "1", "2", "3", "4", "5", "Mediana", "Q1", "Q3", "Média", "% 4–5"]
    r.append(_md_tabela(lik_nov, cols, nomes) if not lik_nov.empty else "Sem dados.")
    r += ["", f"Pergunta comparativa N2 — {PREFIXO.sub('', comp['titulo']).strip()}", ""]
    r.append("; ".join(f"{o}: {comparativa.get(o, 0)}" for o in comp["opcoes"]) if comparativa else "Sem dados.")
    r += ["", "### 3.3 Objetivos educacionais", ""]
    r.append(_md_tabela(lik_ger, cols, nomes) if not lik_ger.empty else "Sem dados.")
    r += ["", "### 3.4 Respostas abertas", "", "Ver `respostas_abertas.md` e a codificação temática do autor.", "",
          "## 4. Interpretação (a escrever pelo autor)", "",
          "- Relacione cada interpretação a um dado das seções 2 e 3 e a um artigo do protocolo.",
          "- Não generalize além da amostra; ver ameaças à validade no protocolo.", ""]
    with open(os.path.join(pasta_saida, "relatorio.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(r))

    with open(os.path.join(pasta_saida, "tabelas.tex"), "w", encoding="utf-8") as f:
        f.write("% Gerado por avaliacao/analisar_respostas.py\n")
        f.write(tabela_tex_likert(lik_nov, "Respostas às perguntas sobre a novidade.", "tab:res-novidade"))
        f.write(tabela_tex_likert(lik_ger, "Respostas às perguntas sobre os objetivos educacionais.", "tab:res-gerais"))
    return {"n": n, "total": total, "excluidos": excluidos, "sus": sus_d}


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
