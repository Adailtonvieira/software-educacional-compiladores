"""Testes do endpoint POST /api/analisar com o bloco semântico (contrato da Etapa 5)."""

import pytest

from app import app


@pytest.fixture
def cliente():
    app.config["TESTING"] = True
    with app.test_client() as c:
        yield c


def analisar(cliente, codigo):
    r = cliente.post("/api/analisar", json={"codigo": codigo})
    assert r.status_code == 200
    return r.get_json()


def test_programa_valido_retorna_tokens_ast_tabela_e_sucesso(cliente):
    d = analisar(cliente, "resultado = 10 + 5 * 2\nprint(resultado)\n")
    assert d["lexico"]["sucesso"] and d["sintatico"]["sucesso"]
    sem = d["semantico"]
    assert sem["executado"] is True and sem["sucesso"] is True and sem["erros"] == [] and sem["avisos"] == []
    assert sem["tabelaSimbolos"][0] == {**sem["tabelaSimbolos"][0], "nome": "resultado", "tipo": "int",
                                        "escopo": "global", "linha": 1, "coluna": 1, "inicializado": True}
    assert sem["escopos"][0]["nome"] == "global"
    assert d["etapas"]["semantica"] == "ok" and d["sucesso_total"] is True


def test_erro_semantico_retorna_erros_e_tabela_parcial(cliente):
    d = analisar(cliente, "x = 10\ntotal = x + y\n")
    sem = d["semantico"]
    assert sem["sucesso"] is False and d["etapas"]["semantica"] == "erro" and d["sucesso_total"] is False
    assert [s["nome"] for s in sem["tabelaSimbolos"]] == ["x", "total"]
    e = sem["erros"][0]
    assert (e["tipo"], e["regra"], e["linha"], e["coluna"]) == ("ERRO_SEMANTICO", "IDENTIFICADOR_NAO_DEFINIDO", 2, 13)


def test_campos_das_etapas_3_e_4_preservados(cliente):
    d = analisar(cliente, "x = 10\ntotal = x + y\n")
    # topo: sucesso/erros continuam significando léxico + sintático
    assert d["sucesso"] is True and d["erros"] == []
    for campo in ("tokens", "ast", "etapas", "lexico", "sintatico"):
        assert campo in d
    assert d["sintatico"]["tokens_consumidos"] == len(d["tokens"])


def test_erro_sintatico_nao_executa_semantica(cliente):
    d = analisar(cliente, "if x > 0\n")
    sem = d["semantico"]
    assert sem["executado"] is False and sem["sucesso"] is False
    assert sem["tabelaSimbolos"] == [] and sem["erros"] == []
    assert "erro sintático" in sem["motivo"]
    assert d["etapas"] == {"lexica": "ok", "sintatica": "erro", "semantica": "nao_executada"}
    assert d["erros"][0]["tipo"] == "ERRO_SINTATICO"


def test_erro_lexico_nao_executa_sintatica_nem_semantica(cliente):
    d = analisar(cliente, "x = @\n")
    assert d["sintatico"]["executado"] is False and d["semantico"]["executado"] is False
    assert "erros léxicos" in d["semantico"]["motivo"]
    assert d["etapas"] == {"lexica": "erro", "sintatica": "nao_executada", "semantica": "nao_executada"}


def test_avisos_nao_impedem_sucesso(cliente):
    d = analisar(cliente, "def f():\n    return 1\ndef f():\n    return 2\n")
    sem = d["semantico"]
    assert sem["sucesso"] is True and sem["erros"] == []
    assert sem["avisos"][0]["tipo"] == "AVISO_SEMANTICO"


def test_requisicao_vazia_continua_400(cliente):
    r = cliente.post("/api/analisar", json={"codigo": ""})
    assert r.status_code == 400 and "vazio" in r.get_json()["erro"]


def test_mensagem_nao_expoe_detalhes_internos(cliente):
    d = analisar(cliente, "y = x + 'a'\nreturn 1\n")
    for e in d["semantico"]["erros"]:
        texto = " ".join(str(e[k]) for k in ("mensagem", "explicacao", "dica"))
        assert "Traceback" not in texto and ".py" not in texto and "analisador" not in texto


def test_rota_de_regras(cliente):
    r = cliente.get("/api/semantica/regras")
    assert r.status_code == 200
    d = r.get_json()
    codigos = {x["codigo"] for x in d["regras"]}
    assert {"IDENTIFICADOR_NAO_DEFINIDO", "NUMERO_DE_ARGUMENTOS", "TIPOS_INCOMPATIVEIS",
            "RETORNO_FORA_DE_FUNCAO", "PARAMETRO_DUPLICADO"} <= codigos
    assert any(e["nome"] == "print" for e in d["embutidas"])


def test_entrada_grande_valida_nao_quebra(cliente):
    codigo = "".join(f"v{i} = {i}\n" for i in range(400))
    assert len(codigo) < 5000
    d = analisar(cliente, codigo)
    assert d["semantico"]["sucesso"] and len(d["semantico"]["tabelaSimbolos"]) == 400
