"""Testes do analisador semântico (Etapa 5).

Para cada regra há ao menos um caso positivo (programa válido que NÃO deve gerar
o diagnóstico) e um negativo (programa que viola a regra). Os resultados
esperados foram escritos a partir das regras do Python documentadas em
docs/semantica.md, e não a partir da saída do analisador.
"""

import pytest

from analisador import analisar_lexico, analisar_sintatico, analisar_semantico, REGRAS


def semantica(codigo):
    tokens, erros_lex = analisar_lexico(codigo)
    assert not erros_lex, erros_lex
    ast, erros_sin = analisar_sintatico(codigo, tokens)
    assert not erros_sin, erros_sin
    tabela, escopos, erros, avisos = analisar_semantico(ast, tokens)
    return {"tabela": tabela, "escopos": escopos, "erros": erros, "avisos": avisos, "ast": ast}


def regras(r):
    return [e["regra"] for e in r["erros"]]


def simbolo(r, nome, escopo="global"):
    achados = [s for s in r["tabela"] if s["nome"] == nome and s["escopo"] == escopo]
    assert len(achados) == 1, (nome, escopo, r["tabela"])
    return achados[0]


def sem_erros(codigo):
    r = semantica(codigo)
    assert r["erros"] == [], r["erros"]
    return r


# ------------------------------------------------------------------ nomes não definidos
def test_variavel_definida_antes_do_uso_e_valida():
    r = sem_erros("x = 10\ny = x + 5\n")
    assert simbolo(r, "x")["usado"] is True
    assert simbolo(r, "y")["usado"] is False


def test_ct60_variavel_usada_sem_atribuicao():
    r = semantica("y = x + 1\n")
    assert regras(r) == ["IDENTIFICADOR_NAO_DEFINIDO"]
    e = r["erros"][0]
    assert (e["linha"], e["coluna"], e["lexema"]) == (1, 5, "x")
    assert e["tipo"] == "ERRO_SEMANTICO" and e["gravidade"] == "erro"
    assert "linha 1, coluna 5" in e["mensagem"] and "'x'" in e["mensagem"]


def test_exemplo_do_enunciado_total_nao_declarado():
    r = semantica("x = 10\nprint(total + x)\n")
    assert regras(r) == ["IDENTIFICADOR_NAO_DEFINIDO"]
    assert r["erros"][0]["lexema"] == "total"


def test_uso_antes_da_atribuicao_no_modulo():
    r = semantica("print(x)\nx = 1\n")
    assert regras(r) == ["USO_ANTES_DA_ATRIBUICAO"]
    assert "linha 2" in r["erros"][0]["mensagem"]


def test_atribuicao_que_le_a_propria_variavel_antes_de_existir():
    assert regras(semantica("x = x + 1\n")) == ["USO_ANTES_DA_ATRIBUICAO"]


def test_while_com_contador_definido_antes_e_valido():
    sem_erros("i = 0\nwhile i < 3:\n    i = i + 1\n")


def test_while_com_contador_nao_definido():
    r = semantica("while i < 3:\n    i = i + 1\n")
    assert regras(r) == ["USO_ANTES_DA_ATRIBUICAO"]


def test_sugestao_de_nome_parecido():
    r = semantica("total = 1\nprint(totl)\n")
    assert "Você quis dizer 'total'?" in r["erros"][0]["dica"]


def test_sem_cascata_mesmo_nome_relatado_uma_vez_e_sem_erro_de_tipo():
    r = semantica("y = z + 1\nw = z * 'a'\nprint(z)\n")
    assert regras(r) == ["IDENTIFICADOR_NAO_DEFINIDO"]


def test_nomes_diferentes_geram_erros_diferentes():
    assert regras(semantica("y = a + b\n")) == ["IDENTIFICADOR_NAO_DEFINIDO", "IDENTIFICADOR_NAO_DEFINIDO"]


# ------------------------------------------------------------------ escopos de função
def test_parametro_visivel_no_corpo():
    sem_erros("def dobro(n):\n    return n * 2\n")


def test_variavel_local_nao_visivel_fora_da_funcao():
    r = semantica("def f():\n    local = 1\n    return local\nprint(local)\n")
    assert regras(r) == ["IDENTIFICADOR_NAO_DEFINIDO"]
    assert r["erros"][0]["linha"] == 4


def test_funcao_le_global():
    sem_erros("taxa = 2\ndef f(x):\n    return x * taxa\nprint(f(3))\n")


def test_funcao_le_global_definida_depois_do_def():
    # O corpo só executa quando a função é chamada; no nível do módulo a chamada vem depois.
    sem_erros("def f():\n    return limite\nlimite = 10\nprint(f())\n")


def test_local_lida_antes_da_atribuicao_mesmo_com_global():
    r = semantica("x = 1\ndef f():\n    print(x)\n    x = 2\n")
    assert regras(r) == ["LOCAL_USADA_ANTES_DA_ATRIBUICAO"]
    assert r["erros"][0]["escopo"] == "f"


def test_sombreamento_de_global_por_local_e_parametro():
    r = sem_erros("x = 1\ndef f(x):\n    return x\ndef g():\n    x = 5\n    return x\n")
    assert simbolo(r, "x", "f")["sombreia"] == "global"
    assert simbolo(r, "x", "g")["sombreia"] == "global"
    assert simbolo(r, "x")["sombreia"] is None


def test_if_e_while_nao_criam_escopo():
    r = sem_erros("if True:\n    dentro = 1\nprint(dentro)\n")
    assert simbolo(r, "dentro")["escopo"] == "global"


def test_funcao_aninhada_e_escopos():
    r = sem_erros("def externa(a):\n    def interna(b):\n        return a + b\n    return interna(1)\n")
    nomes = [e["nome"] for e in r["escopos"]]
    assert nomes == ["global", "externa", "externa.interna"]
    assert r["escopos"][2]["pai"] == "externa"
    assert simbolo(r, "b", "externa.interna")["categoria"] == "parametro"


# ------------------------------------------------------------------ funções
def test_ct62_funcao_nao_definida():
    r = semantica("r = f(2)\n")
    assert regras(r) == ["FUNCAO_NAO_DEFINIDA"]


def test_funcoes_embutidas_sao_aceitas():
    sem_erros("nome = input('Nome: ')\nn = int('3')\nprint(len(nome), str(n), float(n), abs(n), bool(n))\n")


def test_funcao_chamada_antes_do_def():
    r = semantica("r = dobro(2)\ndef dobro(n):\n    return n * 2\n")
    assert regras(r) == ["FUNCAO_USADA_ANTES_DA_DEFINICAO"]


def test_funcao_chamada_depois_do_def_e_recursao():
    sem_erros("def fat(n):\n    if n <= 1:\n        return 1\n    return n * fat(n - 1)\nprint(fat(5))\n")


def test_funcao_chama_outra_definida_depois_no_corpo():
    sem_erros("def a():\n    return b()\ndef b():\n    return 1\nprint(a())\n")


def test_ct61_numero_de_argumentos():
    r = semantica("def soma(a, b):\n    return a + b\nr = soma(1)\n")
    assert regras(r) == ["NUMERO_DE_ARGUMENTOS"]
    assert "2 parâmetro(s)" in r["erros"][0]["mensagem"] and "1 argumento(s)" in r["erros"][0]["mensagem"]


def test_numero_de_argumentos_correto():
    sem_erros("def soma(a, b):\n    return a + b\nr = soma(1, 2)\n")


def test_numero_de_argumentos_de_embutida():
    assert regras(semantica("n = len()\n")) == ["NUMERO_DE_ARGUMENTOS"]
    assert regras(semantica("n = input('a', 'b')\n")) == ["NUMERO_DE_ARGUMENTOS"]
    sem_erros("print()\nprint(1, 2, 3)\n")


def test_chamar_variavel_que_nao_e_funcao():
    r = semantica("x = 3\ny = x(2)\n")
    assert regras(r) == ["NAO_E_FUNCAO"]


def test_parametro_duplicado():
    r = semantica("def f(a, a):\n    return a\n")
    assert regras(r) == ["PARAMETRO_DUPLICADO"]
    assert r["erros"][0]["coluna"] == 10


def test_ct63_return_fora_de_funcao():
    r = semantica("return 1\n")
    assert regras(r) == ["RETORNO_FORA_DE_FUNCAO"]


def test_return_dentro_de_funcao_e_valido():
    sem_erros("def f():\n    return\n")


# ------------------------------------------------------------------ tipos
@pytest.mark.parametrize("codigo", [
    "x = 1 + 2.5\n", "x = 'a' + 'b'\n", "x = 'ab' * 3\n", "x = 3 * 'ab'\n", "x = 10 / 4\n",
    "ok = 'a' < 'b'\n", "ok = 1 < 2.5\n", "ok = 'a' == 1\n", "x = -3.5\n", "x = True + 1\n",
])
def test_operacoes_com_tipos_compativeis(codigo):
    sem_erros(codigo)


@pytest.mark.parametrize("codigo, operador", [
    ("x = 'a' + 1\n", "+"),        # CT-64
    ("x = 'a' - 'b'\n", "-"),
    ("x = 'a' * 'b'\n", "*"),
    ("x = 'a' / 2\n", "/"),
    ("x = 2.5 * 'a'\n", "*"),
    ("ok = 'a' < 1\n", "<"),
    ("x = -'a'\n", "-"),
])
def test_ct64_tipos_incompativeis(codigo, operador):
    r = semantica(codigo)
    assert regras(r) == ["TIPOS_INCOMPATIVEIS"]
    assert r["erros"][0]["lexema"] == operador


def test_tipo_inferido_pela_variavel():
    r = semantica("nome = 'Ana'\nidade = 20\nmsg = nome + idade\n")
    assert regras(r) == ["TIPOS_INCOMPATIVEIS"]
    assert "'str' e 'int'" in r["erros"][0]["mensagem"]


def test_tipo_do_retorno_de_funcao():
    r = semantica("def nada():\n    print(1)\nx = nada() + 1\n")
    assert regras(r) == ["TIPOS_INCOMPATIVEIS"]
    assert simbolo(r, "nada")["tipo_retorno"] == "None"


def test_retorno_de_print_e_none():
    assert regras(semantica("x = print(1)\ny = x + 1\n")) == ["TIPOS_INCOMPATIVEIS"]


def test_variavel_com_tipos_diferentes_nao_gera_falso_positivo():
    r = sem_erros("x = 1\nif x > 0:\n    x = 'a'\ny = x + 1\n")
    assert simbolo(r, "x")["tipo"] == "int | str"


def test_parametro_tem_tipo_desconhecido_e_nao_gera_erro():
    r = sem_erros("def f(a):\n    return a + 'x'\n")
    assert simbolo(r, "a", "f")["tipo"] == "desconhecido"


def test_divisao_por_zero_literal():
    assert regras(semantica("x = 10 / 0\n")) == ["DIVISAO_POR_ZERO"]
    assert regras(semantica("x = 10 / 0.0\n")) == ["DIVISAO_POR_ZERO"]
    sem_erros("d = 0\nx = 10 / 2\n")


# ------------------------------------------------------------------ avisos
def test_redefinicao_de_funcao_e_aviso():
    r = semantica("def f():\n    return 1\ndef f():\n    return 2\n")
    assert r["erros"] == []
    assert [a["regra"] for a in r["avisos"]] == ["REDEFINICAO_DE_FUNCAO"]
    assert r["avisos"][0]["tipo"] == "AVISO_SEMANTICO"


def test_variavel_sobrescreve_funcao_e_aviso():
    r = semantica("def f():\n    return 1\nf = 3\n")
    assert [a["regra"] for a in r["avisos"]] == ["REDEFINICAO_DE_FUNCAO"]


def test_sobrescrever_embutida_e_aviso():
    r = semantica("len = 3\n")
    assert r["erros"] == [] and [a["regra"] for a in r["avisos"]] == ["NOME_EMBUTIDO_SOBRESCRITO"]


# ------------------------------------------------------------------ tabela de símbolos
def test_tabela_tem_atributos_minimos():
    r = sem_erros("resultado = 10 + 5 * 2\n")
    s = simbolo(r, "resultado")
    for campo in ("nome", "tipo", "escopo", "linha", "coluna", "inicializado", "usado", "categoria"):
        assert campo in s
    assert (s["tipo"], s["linha"], s["coluna"], s["inicializado"]) == ("int", 1, 1, True)


def test_funcao_na_tabela_com_parametros_e_posicao_do_nome():
    r = sem_erros("def soma(a, b):\n    return a + b\nprint(soma(1, 2))\n")
    s = simbolo(r, "soma")
    assert (s["categoria"], s["linha"], s["coluna"], s["aridade"], s["parametros"]) == ("funcao", 1, 5, 2, ["a", "b"])
    assert s["usos"] == [{"linha": 3, "coluna": 7}]


def test_atribuicoes_e_tipos_registrados():
    r = sem_erros("x = 1\nx = 2.5\n")
    s = simbolo(r, "x")
    assert [a["tipo"] for a in s["atribuicoes"]] == ["int", "float"]
    assert s["tipo"] == "int | float"


def test_posicoes_da_tabela_coincidem_com_nos_da_ast():
    r = sem_erros("total = 0\ndef soma(a, b):\n    return a + b\ntotal = soma(1, 2)\n")
    nos = []

    def visitar(n):
        nos.append(n)
        for f in n["filhos"]:
            visitar(f)
    visitar(r["ast"])
    for s in r["tabela"]:
        ref = s["no"]
        assert any(n["tipo"] == ref["tipo"] and n["linha"] == ref["linha"] and n["coluna"] == ref["coluna"]
                   for n in nos), s


def test_erros_referem_se_a_nos_existentes_na_ast():
    r = semantica("y = x + 'a'\nz = 1 / 0\nreturn 2\n")
    nos = []

    def visitar(n):
        nos.append((n["tipo"], n["linha"], n["coluna"]))
        for f in n["filhos"]:
            visitar(f)
    visitar(r["ast"])
    assert r["erros"]
    for e in r["erros"]:
        assert (e["no"]["tipo"], e["no"]["linha"], e["no"]["coluna"]) in nos


def test_todo_diagnostico_tem_campos_do_contrato_e_regra_catalogada():
    r = semantica("y = x + 1\nreturn 1\ndef f(a, a):\n    return a\nlen = 2\n")
    for d in r["erros"] + r["avisos"]:
        for campo in ("tipo", "gravidade", "regra", "titulo", "linha", "coluna", "inicio", "fim", "mensagem",
                      "explicacao", "dica", "escopo", "no"):
            assert campo in d, (campo, d)
        assert d["regra"] in REGRAS and d["explicacao"] == REGRAS[d["regra"]]["explicacao"]


# ------------------------------------------------------------------ bordas
def test_programa_so_com_comentarios():
    r = sem_erros("# nada\n")
    assert r["tabela"] == [] and [e["nome"] for e in r["escopos"]] == ["global"]


def test_apenas_expressoes_com_literais():
    r = sem_erros("1 + 2\nprint('oi')\n")
    assert r["tabela"] == []


def test_programa_combinado_valido():
    sem_erros(
        "def dobro(n):\n    return n * 2\n"
        "total = 0\ni = 1\nwhile i <= 3:\n    total = total + dobro(i)\n    i = i + 1\n"
        "if total > 10:\n    print(\"grande\")\nelse:\n    print(\"pequeno\")\n"
    )


def test_varios_erros_em_ordem_de_posicao():
    r = semantica("a = b\nreturn 1\nc = 'x' - 1\n")
    assert [e["linha"] for e in r["erros"]] == [1, 2, 3]
