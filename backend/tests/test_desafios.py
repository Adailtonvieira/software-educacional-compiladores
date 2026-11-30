"""Testes do modo desafio: as perguntas e respostas vêm da análise real do código."""

import pytest

from app import app, analisar
from desafios import gerar_desafios


def desafios(codigo):
    return gerar_desafios(analisar(codigo), codigo)


def resposta(p):
    return p["opcoes"][p["resposta"]]


def por_tipo(ds, tipo):
    achados = [p for p in ds if p["tipo"] == tipo]
    assert achados, (tipo, [p["tipo"] for p in ds])
    return achados[0]


@pytest.fixture
def cliente():
    app.config["TESTING"] = True
    with app.test_client() as c:
        yield c


@pytest.mark.parametrize("codigo, esperado", [
    ("x = 1 + 2", "Não tem erros"),
    ("x = @", "Erro léxico"),
    ("if x > 0\n    y = 1\n", "Erro sintático"),
    ("y = z + 1", "Erro semântico"),
    ("def f():\n    return 1\ndef f():\n    return 2\n", "Não tem erros"),   # aviso não é erro
])
def test_primeira_pergunta_e_sempre_o_tipo_de_erro(codigo, esperado):
    ds = desafios(codigo)
    assert ds[0]["tipo"] == "fase" and resposta(ds[0]) == esperado


def test_no_maximo_tres_perguntas_com_campos_completos():
    for codigo in ("x = 1 + 2 * 3", "y = z + 1\nw = 2\n", "x = @", "if x > 0\n    y = 1\n"):
        ds = desafios(codigo)
        assert 1 <= len(ds) <= 3
        for i, p in enumerate(ds):
            assert p["id"] == f"q{i + 1}"
            assert set(p) >= {"tipo", "enunciado", "opcoes", "resposta", "explicacao", "foco"}
            assert 0 <= p["resposta"] < len(p["opcoes"]) and len(set(p["opcoes"])) == len(p["opcoes"]) >= 2


@pytest.mark.parametrize("codigo, raiz, trecho", [
    ("x = 1 + 2 * 3", "'+' (coluna 7)", "precedência maior"),
    ("x = (1 + 2) * 3", "'*' (coluna 13)", "parênteses"),
    ("x = 10 - 3 - 2", "'-' (coluna 12)", "associam à esquerda"),
    ("x = 10 - (3 - 2)", "'-' (coluna 8)", "parênteses"),
    ("ok = 1 + 2 >= 3 * 4", "'>=' (coluna 12)", "menor precedência"),
])
def test_raiz_da_expressao_igual_a_ast(codigo, raiz, trecho):
    p = por_tipo(desafios(codigo), "raiz")
    assert resposta(p) == raiz and trecho in p["explicacao"]
    # a raiz respondida é exatamente o nó raiz do lado direito na AST
    rhs = analisar(codigo)["ast"]["filhos"][0]["filhos"][1]
    assert raiz == f"'{rhs['valor']}' (coluna {rhs['coluna']})"


def test_linha_do_erro_e_regra_semantica():
    codigo = "nome = 'a'\nidade = 2\nm = nome + idade\n"
    ds = desafios(codigo)
    assert resposta(por_tipo(ds, "linha_erro")) == "Linha 3"
    regra = por_tipo(ds, "regra")
    assert resposta(regra) == "Tipos incompatíveis na operação" and len(regra["opcoes"]) == 4
    assert "Erro semântico na linha" not in regra["explicacao"]


def test_escopo_e_tipo():
    ds = desafios("x = 10\ndef dobro(x):\n    r = x * 2\n    return r\nprint(dobro(x))\n")
    assert resposta(por_tipo(ds, "escopo")) == "dobro"
    assert resposta(por_tipo(ds, "tipo")) == "int"


def test_quantidade_de_tokens_confere_com_o_scanner():
    codigo = "if x > 0\n    y = 1\n"
    p = por_tipo(desafios(codigo), "tokens")
    n = len([t for t in analisar(codigo)["tokens"] if t["linha"] == 1])
    assert resposta(p) == str(n) == "4"


def test_mesmo_codigo_gera_o_mesmo_desafio():
    codigo = "nome = 'a'\nidade = 2\nm = nome + idade\n"
    assert desafios(codigo) == desafios(codigo)


def test_endpoint_desafios(cliente):
    r = cliente.post("/api/desafios", json={"codigo": "x = 1 + 2 * 3"})
    assert r.status_code == 200
    d = r.get_json()
    assert d["desafios"][0]["tipo"] == "fase"
    assert d["analise"]["semantico"]["sucesso"] is True and d["analise"]["ast"]["tipo"] == "Programa"


def test_endpoint_desafios_valida_entrada(cliente):
    assert cliente.post("/api/desafios", json={"codigo": ""}).status_code == 400
    assert cliente.post("/api/desafios", json={"codigo": 1}).status_code == 400
    assert cliente.post("/api/desafios", data="x", content_type="text/plain").status_code == 400
