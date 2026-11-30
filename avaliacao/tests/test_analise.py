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

import pandas as pd
import pytest

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))

import analisar_respostas as ar  # noqa: E402
import gerar_apps_script  # noqa: E402

INST = ar.carregar_instrumento()


def _perguntas():
    """As perguntas do formulário (o consentimento é só a porta de entrada)."""
    i = INST
    return i["perfil"] + i["objetivas"] + i["novidade"] + i["gerais"] + [i["adjetivo"]] + i["abertas"]


# ------------------------------------------------------------------ instrumento
def test_formulario_tem_oito_perguntas():
    assert len(_perguntas()) == 8


def test_titulos_tem_prefixo_igual_ao_id_e_ids_unicos():
    ids = []
    for it in _perguntas() + [INST["consentimento"]]:
        m = ar.PREFIXO.match(it["titulo"])
        assert m and m.group(1) == it["id"], it
        ids.append(it["id"])
    assert len(ids) == len(set(ids))


def test_ha_pergunta_explicita_sobre_a_novidade():
    n1 = next(n for n in INST["novidade"] if n["id"] == "N1")
    assert "nó" in n1["titulo"] and "token" in n1["titulo"] and "código" in n1["titulo"]


def test_tem_objetiva_escala_e_aberta():
    assert INST["objetivas"] and INST["novidade"] and INST["abertas"]
    for q in INST["objetivas"]:
        assert q["correta"] in q["opcoes"]


def test_limiar_do_adjetivo_existe_na_escala():
    assert ar.ADJ_LIMIAR in INST["adjetivo"]["opcoes"]
    assert list(ar.BANGOR_MEDIAS) == INST["adjetivo"]["opcoes"]


def test_apps_script_sincronizado_com_instrumento():
    with open(os.path.join(os.path.dirname(AQUI), "criar_formulario.gs"), encoding="utf-8") as f:
        assert f.read() == gerar_apps_script.gerar(), "rode: python avaliacao/gerar_apps_script.py"


@pytest.mark.skipif(shutil.which("node") is None, reason="node não instalado")
def test_apps_script_tem_sintaxe_valida(tmp_path):
    js = tmp_path / "f.js"
    js.write_text(gerar_apps_script.gerar(), encoding="utf-8")
    subprocess.run(["node", "--check", str(js)], check=True)


# ------------------------------------------------------------------ ponta a ponta (dados sintéticos)
def _linha(tcle, situacao, o1_ok, notas, adj, aberta=""):
    i = INST
    d = {"Carimbo de data/hora": "2026/12/01 10:00:00", i["consentimento"]["titulo"]: tcle,
         i["perfil"][0]["titulo"]: situacao,
         i["objetivas"][0]["titulo"]: i["objetivas"][0]["correta"] if o1_ok else "Não sei",
         i["adjetivo"]["titulo"]: adj, i["abertas"][0]["titulo"]: aberta}
    for it, nota in zip(i["novidade"] + i["gerais"], notas):
        d[it["titulo"]] = str(nota)
    return d


def _gerar(tmp_path, linhas):
    caminho = tmp_path / "respostas.csv"
    with open(caminho, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(linhas[0]))
        w.writeheader()
        w.writerows(linhas)
    saida = tmp_path / "out"
    return ar.gerar(str(caminho), str(saida)), saida


def test_ponta_a_ponta(tmp_path):
    res, saida = _gerar(tmp_path, [
        _linha("Concordo em participar", "Já cursei", True, [5, 4, 5, 4], "Excelente", "Zoom poderia ser maior"),
        _linha("Concordo em participar", "Estou cursando", False, [3, 3, 4, 3], "Razoável"),
        _linha("Concordo em participar", "Já cursei", True, [4, 5, 4, 5], "Boa"),
        _linha("Não concordo", "Já cursei", False, [1, 1, 1, 1], "Ruim"),  # excluída
    ])
    assert (res["n"], res["total"], res["excluidos"]) == (3, 4, 1)

    lik = pd.read_csv(saida / "likert_itens.csv")
    n1 = lik[lik["id"] == "N1"].iloc[0]
    assert (n1["n"], n1["n3"], n1["n4"], n1["n5"], n1["mediana"]) == (3, 1, 1, 1, 4)
    assert n1["concordam_pct"] == pytest.approx(200 / 3)

    adj = res["adjetivo"]
    assert (adj["n"], adj["mediana"], adj["acima_limiar"]) == (3, "Boa", 2)

    obj = pd.read_csv(saida / "objetivas.csv").iloc[0]
    assert (obj["n"], obj["acertos"], obj["nao_sei"]) == (3, 2, 1)

    perfil = pd.read_csv(saida / "perfil.csv")
    assert perfil.set_index("opcao")["n"].to_dict() == {"Estou cursando": 1, "Já cursei": 2, "Ainda não cursei": 0}

    for nome in ("relatorio.md", "respostas_abertas.md", "likert.png", "adjetivo.png", "tabelas.tex"):
        assert (saida / nome).exists(), nome
    rel = (saida / "relatorio.md").read_text(encoding="utf-8")
    assert "analisadas: **3**" in rel and "Fatos observados" in rel and "Percepções relatadas" in rel
    assert "Zoom poderia ser maior" in (saida / "respostas_abertas.md").read_text(encoding="utf-8")


def test_mediana_do_adjetivo_entre_duas_categorias(tmp_path):
    res, _ = _gerar(tmp_path, [
        _linha("Concordo em participar", "Já cursei", True, [4] * 4, "Razoável"),
        _linha("Concordo em participar", "Já cursei", True, [4] * 4, "Boa"),
    ])
    assert res["adjetivo"]["mediana"] == "entre Razoável e Boa"
