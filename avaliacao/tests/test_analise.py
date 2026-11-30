"""Testes do instrumento e do script de análise.

Os dados usados aqui são SINTÉTICOS, criados apenas para verificar os cálculos;
não são respostas de participantes. Rodar na raiz do repositório:

    python -m pytest avaliacao/tests -q
"""

import csv
import os
import shutil
import subprocess
import sys

import pytest

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))

import analisar_respostas as ar  # noqa: E402
import gerar_apps_script  # noqa: E402

INST = ar.carregar_instrumento()


# ------------------------------------------------------------------ SUS
@pytest.mark.parametrize("notas, esperado", [
    ([3] * 10, 50.0),
    ([5, 1] * 5, 100.0),
    ([1, 5] * 5, 0.0),
    ([4, 2, 4, 2, 4, 2, 4, 2, 4, 2], 75.0),
    ([5, 2, 4, 1, 4, 2, 5, 1, 4, 3], 82.5),  # (4+3+3+4+3+3+4+4+3+2) * 2,5
])
def test_escore_sus(notas, esperado):
    assert ar.escore_sus(notas) == esperado


def test_sus_com_item_em_branco_nao_tem_escore():
    assert ar.escore_sus([3] * 9 + [None]) is None


def test_sus_fora_da_escala():
    with pytest.raises(ValueError):
        ar.escore_sus([6] + [3] * 9)


# ------------------------------------------------------------------ instrumento
def _todos_itens():
    i = INST
    itens = [i["consentimento"], i["adjetivo"], i["comparativa"], i["tarefas"]["aberta"]]
    for chave in ("perfil", "objetivas", "sus", "novidade", "gerais", "abertas"):
        itens += i[chave]
    itens += i["tarefas"]["itens"]
    return itens


def test_titulos_tem_prefixo_igual_ao_id_e_ids_unicos():
    ids = []
    for it in _todos_itens():
        m = ar.PREFIXO.match(it["titulo"])
        assert m and m.group(1) == it["id"], it
        ids.append(it["id"])
    assert len(ids) == len(set(ids))


def test_sus_tem_dez_itens_na_ordem():
    assert [s["id"] for s in INST["sus"]] == [f"SUS{k}" for k in range(1, 11)]


def test_ha_pergunta_explicita_sobre_a_novidade():
    n1 = next(n for n in INST["novidade"] if n["id"] == "N1")
    assert "nó" in n1["titulo"] and "token" in n1["titulo"] and "código" in n1["titulo"]


def test_resposta_correta_das_objetivas_esta_entre_as_opcoes():
    for q in INST["objetivas"]:
        assert q["correta"] in q["opcoes"]


def test_apps_script_sincronizado_com_instrumento():
    with open(os.path.join(os.path.dirname(AQUI), "criar_formulario.gs"), encoding="utf-8") as f:
        assert f.read() == gerar_apps_script.gerar(), "rode: python avaliacao/gerar_apps_script.py"


@pytest.mark.skipif(shutil.which("node") is None, reason="node não instalado")
def test_apps_script_tem_sintaxe_valida(tmp_path):
    js = tmp_path / "f.js"
    js.write_text(gerar_apps_script.gerar(), encoding="utf-8")
    subprocess.run(["node", "--check", str(js)], check=True)


# ------------------------------------------------------------------ ponta a ponta (dados sintéticos)
def _linha(inst, tcle, sus, adj, nov, ger, tarefa, obj_ok):
    d = {"Carimbo de data/hora": "2026/12/01 10:00:00"}
    d[inst["consentimento"]["titulo"]] = tcle
    for p in inst["perfil"]:
        d[p["titulo"]] = p["opcoes"][0]
    for t in inst["tarefas"]["itens"]:
        d[t["titulo"]] = tarefa
    d[inst["tarefas"]["aberta"]["titulo"]] = "A multiplicação fica mais embaixo na árvore."
    for q in inst["objetivas"]:
        d[q["titulo"]] = q["correta"] if obj_ok else "Não sei"
    for s, v in zip(inst["sus"], sus):
        d[s["titulo"]] = str(v)
    d[inst["adjetivo"]["titulo"]] = adj
    for n in inst["novidade"]:
        d[n["titulo"]] = "Não se aplica" if n["id"] == "IA1" else str(nov)
    d[inst["comparativa"]["titulo"]] = "Mais útil"
    for g in inst["gerais"]:
        d[g["titulo"]] = str(ger)
    for a in inst["abertas"]:
        d[a["titulo"]] = ""
    return d


def test_ponta_a_ponta(tmp_path):
    linhas = [
        _linha(INST, "Concordo em participar", [5, 1] * 5, "Excelente", 5, 4, "Concluí sem ajuda", True),
        _linha(INST, "Concordo em participar", [3] * 10, "Razoável", 3, 3, "Concluí com ajuda", False),
        _linha(INST, "Concordo em participar", [4, 2] * 5, "Boa", 4, 5, "Concluí sem ajuda", True),
        _linha(INST, "Não concordo", [1] * 10, "Ruim", 1, 1, "Não tentei", False),  # deve ser excluída
    ]
    csv_path = tmp_path / "respostas.csv"
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(linhas[0]))
        w.writeheader()
        w.writerows(linhas)

    saida = tmp_path / "out"
    res = ar.gerar(str(csv_path), str(saida))

    assert (res["n"], res["total"], res["excluidos"]) == (3, 4, 1)
    assert res["sus"]["n"] == 3
    assert res["sus"]["media"] == pytest.approx((100 + 50 + 75) / 3)
    assert res["sus"]["mediana"] == 75

    import pandas as pd
    lik = pd.read_csv(saida / "likert_itens.csv")
    n1 = lik[lik["id"] == "N1"].iloc[0]
    assert (n1["n"], n1["n3"], n1["n4"], n1["n5"], n1["mediana"]) == (3, 1, 1, 1, 4)
    ia = lik[lik["id"] == "IA1"].iloc[0]
    assert (ia["n"], ia["nao_se_aplica"]) == (0, 3)

    obj = pd.read_csv(saida / "objetivas.csv")
    assert obj["acertos"].tolist() == [2, 2, 2] and obj["nao_sei"].tolist() == [1, 1, 1]

    tar = pd.read_csv(saida / "tarefas.csv")
    assert tar.iloc[0]["Concluí sem ajuda"] == 2 and tar.iloc[0]["Concluí com ajuda"] == 1

    for nome in ("relatorio.md", "respostas_abertas.md", "sus.png", "likert_novidade.png",
                 "likert_geral.png", "tabelas.tex"):
        assert (saida / nome).exists(), nome
    rel = (saida / "relatorio.md").read_text(encoding="utf-8")
    assert "analisadas: **3**" in rel and "Fatos observados" in rel and "Percepções relatadas" in rel
