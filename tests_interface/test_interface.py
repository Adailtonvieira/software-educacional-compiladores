"""Testes automatizados da interface (navegador real, via Playwright).

Rodam FORA do Docker, contra a aplicação já em execução:

    docker compose up -d --build
    pip install pytest playwright
    playwright install chromium
    pytest tests_interface -v

Variáveis opcionais: BASE_URL (padrão http://localhost:8080) e
NAVEGADOR_CANAL (ex.: "chrome" para usar o Chrome instalado).
Se a aplicação não estiver acessível, os testes são pulados (skip).
"""

import json
import os
import urllib.request

import pytest

playwright_sync = pytest.importorskip("playwright.sync_api")

BASE_URL = os.environ.get("BASE_URL", "http://localhost:8080")


def _app_no_ar():
    try:
        urllib.request.urlopen(BASE_URL, timeout=3)
        return True
    except Exception:
        return False


pytestmark = pytest.mark.skipif(not _app_no_ar(), reason=f"Interface não acessível em {BASE_URL}")


@pytest.fixture(scope="module")
def navegador():
    with playwright_sync.sync_playwright() as p:
        canal = os.environ.get("NAVEGADOR_CANAL")
        b = p.chromium.launch(channel=canal) if canal else p.chromium.launch()
        yield b
        b.close()


@pytest.fixture
def pagina(navegador):
    pg = navegador.new_page(viewport={"width": 1280, "height": 900})
    erros_js = []
    pg.on("pageerror", lambda e: erros_js.append(str(e)))
    pg.goto(BASE_URL)
    pg.wait_for_timeout(300)
    yield pg
    assert erros_js == [], f"Erros de JavaScript na página: {erros_js}"
    pg.close()


def analisar(pg, codigo):
    pg.fill("#codigo", codigo)
    pg.click("#btnAnalisar")
    pg.wait_for_selector("#etapas .etapa:not(:has-text('aguardando'))")
    pg.wait_for_timeout(200)


# ---------------------------------------------------------------- fluxo principal

def test_codigo_valido_mostra_tokens_e_arvore(pagina):
    analisar(pagina, "resultado = 10 + 5 * 2")
    assert pagina.locator("#tabela-tokens tbody tr").count() == 7
    assert "Léxica: concluída" in pagina.inner_text("#etapas")
    assert "Sintática: concluída" in pagina.inner_text("#etapas")
    tipos = pagina.locator("#ast-hierarquica .no-tipo").all_inner_texts()
    assert tipos[:3] == ["Programa", "Atribuicao", "Identificador"]
    assert tipos.count("OperacaoBinaria") == 2


def test_erro_sintatico_mostra_posicao_e_nao_gera_arvore(pagina):
    analisar(pagina, "if x > 0\n    y = 1")
    msgs = pagina.inner_text("#mensagens")
    assert "Erro sintático" in msgs and "Linha 1, coluna 9" in msgs
    assert "Esperado ':' ao final do if" in msgs
    assert "Árvore não gerada" in pagina.inner_text("#ast-hierarquica")
    assert pagina.locator("#tabela-tokens tbody tr").count() == 7   # tokens continuam visíveis


def test_erro_lexico_e_distinto_do_sintatico(pagina):
    analisar(pagina, "x = @\ny = 2")
    etapas = pagina.inner_text("#etapas")
    assert "Léxica: com erros" in etapas and "Sintática: não executada" in etapas
    msgs = pagina.inner_text("#mensagens")
    assert "Erros léxicos (1)" in msgs and "Erro sintático" not in msgs
    assert "não foi executada" in msgs
    assert pagina.locator("#codigo-classificado .cat-ERRO").count() == 1


def test_entrada_vazia_e_limite_de_tamanho(pagina):
    pagina.fill("#codigo", "")
    pagina.click("#btnAnalisar")
    assert "Digite um código" in pagina.inner_text("#mensagens")
    pagina.fill("#codigo", "x = 1\n" * 900)       # 5400 caracteres
    assert "excedido" in pagina.get_attribute("#contador", "class")
    pagina.click("#btnAnalisar")
    assert "o limite é 5000" in pagina.inner_text("#mensagens")


# ---------------------------------------------------------------- interação com a árvore

def test_clicar_no_no_destaca_token_e_mostra_regra(pagina):
    analisar(pagina, "resultado = 10 + 5 * 2")
    pagina.click("#ast-hierarquica .no[data-tipo='OperacaoBinaria'] >> nth=1")   # o nó '*'
    linha = pagina.locator("#tabela-tokens tr.destacado")
    assert linha.count() == 1 and "*" in linha.inner_text()
    detalhe = pagina.inner_text("#no-detalhe")
    assert "termo =" in detalhe and "de 1:18 até 1:22" in detalhe
    sel = pagina.evaluate("() => { const c = document.getElementById('codigo'); return c.value.slice(c.selectionStart, c.selectionEnd); }")
    assert sel == "5 * 2"


def test_expandir_e_recolher(pagina):
    analisar(pagina, "if a > 1:\n    b = 2")
    pagina.click("#recolher")
    assert pagina.evaluate("() => [...document.querySelectorAll('#ast-hierarquica details')].every(d => !d.open)")
    pagina.click("#expandir")
    assert pagina.evaluate("() => [...document.querySelectorAll('#ast-hierarquica details')].every(d => d.open)")


def test_visao_grafica_tem_os_mesmos_nos(pagina):
    analisar(pagina, "def f(a):\n    return a * 2")
    n_hier = pagina.locator("#ast-hierarquica .no").count()
    pagina.click("#verGrafica")
    assert pagina.locator("#ast-grafica g.n").count() == n_hier


def test_filtro_por_tipo(pagina):
    analisar(pagina, "resultado = 10 + 5 * 2")
    pagina.select_option("#filtroTipo", "LiteralInteiro")
    assert pagina.locator("#ast-hierarquica .no.filtrado").count() == 3
    assert pagina.locator("#ast-hierarquica .no.esmaecido").count() == 5


def test_exportar_json(pagina):
    analisar(pagina, "x = 1")
    with pagina.expect_download() as d:
        pagina.click("#exportar")
    caminho = d.value.path()
    with open(caminho, encoding="utf-8") as f:
        ast = json.load(f)
    assert ast["tipo"] == "Programa" and ast["filhos"][0]["tipo"] == "Atribuicao"


def test_passo_a_passo_percorre_todos_os_nos(pagina):
    analisar(pagina, "resultado = 10 + 5 * 2")
    total = pagina.locator("#ast-hierarquica .no").count()
    pagina.click("#passoIniciar")
    assert f"Passo 1 de {total}" in pagina.inner_text("#passo-texto")
    for _ in range(total - 1):
        pagina.click("#passoProximo")
    assert f"Passo {total} de {total}" in pagina.inner_text("#passo-texto")
    assert "Programa" in pagina.inner_text("#passo-texto")
    assert pagina.locator("#ast-hierarquica .no.futuro").count() == 0
    pagina.click("#passoSair")
    assert pagina.locator("#passo-texto.oculto").count() == 1


# ---------------------------------------------------------------- consistência entre visualizações

def test_posicoes_da_arvore_coincidem_com_a_tabela(pagina):
    analisar(pagina, "i = 0\nwhile i < 3:\n    print(i)\n    i = i + 1")
    pos_tabela = set(pagina.eval_on_selector_all("#tabela-tokens tbody tr", "rs => rs.map(r => r.dataset.pos)"))
    pos_nos = pagina.eval_on_selector_all(
        "#ast-hierarquica .no:not([data-tipo='Programa'])", "ns => ns.map(n => n.dataset.noPos)")
    assert pos_nos and set(pos_nos) <= pos_tabela


def test_todos_os_exemplos_analisam_sem_quebrar(pagina):
    opcoes = pagina.eval_on_selector_all("#exemplos optgroup", "gs => gs.map(g => [g.label, [...g.children].map(o => o.textContent)])")
    for grupo, nomes in opcoes:
        for nome in nomes:
            pagina.select_option("#exemplos", label=nome)
            pagina.click("#btnAnalisar")
            pagina.wait_for_timeout(250)
            etapas = pagina.inner_text("#etapas")
            if grupo in ("Válidos", "Avisos semânticos"):
                assert "Sintática: concluída" in etapas and "Semântica: concluída" in etapas, nome
            elif grupo == "Erros léxicos":
                assert "Léxica: com erros" in etapas and "Semântica: não executada" in etapas, nome
            elif grupo == "Erros semânticos":       # grupo novo na Etapa 5
                assert "Sintática: concluída" in etapas and "Semântica: com erros" in etapas, nome
            else:
                assert "Sintática: com erros" in etapas and "Semântica: não executada" in etapas, nome


def test_tela_estreita_sem_rolagem_horizontal(navegador):
    pg = navegador.new_page(viewport={"width": 390, "height": 844})
    pg.goto(BASE_URL)
    analisar(pg, "resultado = 10 + 5 * 2")
    assert pg.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth + 1")
    pg.close()


# ---------------------------------------------------------------- assistente de IA (opcional)
# Estes testes passam com ou sem o Ollama: verificam que a interface mostra a
# explicação OU um aviso de indisponibilidade, sem quebrar a análise.

def _resposta_ia(pg):
    pg.wait_for_selector("#ia-resposta:not(.oculto) .ia-rotulo:not(.ia-carregando)", timeout=200_000)
    return pg.inner_text("#ia-resposta")


def test_ia_explicar_no(pagina):
    analisar(pagina, "resultado = 10 + 5 * 2")
    pagina.click("#ast-hierarquica .no[data-tipo='OperacaoBinaria'] >> nth=1")
    pagina.click("#no-detalhe .ia-botao")
    texto = _resposta_ia(pagina)
    assert "Explicação gerada por IA" in texto or "indisponível" in texto or "não está instalado" in texto


def test_ia_entender_erro(pagina):
    analisar(pagina, "if x > 0\n    y = 1")
    pagina.click("#mensagens .ia-botao")
    texto = _resposta_ia(pagina)
    assert "Erro na linha 1, coluna 9" in texto or "Explicação gerada por IA" in texto


def test_ia_status_e_professor_virtual_visiveis(pagina):
    assert "Assistente de IA:" in pagina.inner_text("#ia-status")
    assert pagina.locator("#sugestoes button").count() >= 3


def test_zoom_da_arvore_grafica(pagina):
    analisar(pagina, "def dobro(n):\n    return n * 2\ntotal = 0\ni = 1\nwhile i <= 3:\n    total = total + dobro(i)\n    i = i + 1")
    pagina.click("#verGrafica")
    largura = lambda: float(pagina.get_attribute("#ast-grafica svg", "width"))
    quadro = pagina.evaluate("() => document.getElementById('ast-grafica').clientWidth")
    assert largura() <= quadro                       # "Ajustar à tela" é o padrão: a árvore inteira cabe
    pagina.click("#zoomReal")
    assert pagina.inner_text("#zoomValor") == "100%"
    l100 = largura()
    pagina.click("#zoomMenos")
    assert largura() < l100 and pagina.inner_text("#zoomValor") == "80%"
    pagina.click("#zoomMais"); pagina.click("#zoomMais")
    assert largura() > l100
    pagina.click("#zoomAjustar")
    assert largura() <= quadro


# ---------------------------------------------------------------- Etapa 5: análise semântica

def test_tabela_de_simbolos_por_escopo(pagina):
    analisar(pagina, "x = 10\ndef dobro(x):\n    r = x * 2\n    return r\nprint(dobro(x))")
    assert "Semântica: concluída" in pagina.inner_text("#etapas")
    escopos = pagina.eval_on_selector_all("#tabela-simbolos table", "ts => ts.map(t => t.dataset.escopo)")
    assert escopos == ["global", "dobro"]
    glob = pagina.inner_text("#tabela-simbolos table[data-escopo='global']")
    assert "Escopo global" in glob and "dobro" in glob and "função" in glob and "parâmetros: (x)" in glob
    local = pagina.inner_text("#tabela-simbolos table[data-escopo='dobro']")
    assert "parâmetro" in local and "esconde 'x' do escopo global" in local


def test_erro_semantico_com_regra_localizacao_e_sugestao(pagina):
    analisar(pagina, "total = 1\nprint(totl)")
    etapas = pagina.inner_text("#etapas")
    assert "Sintática: concluída" in etapas and "Semântica: com erros" in etapas
    msgs = pagina.inner_text("#mensagens")
    assert "Erros semânticos (1)" in msgs and "SEMÂNTICO" in msgs
    assert "Linha 2, coluna 7" in msgs and "IDENTIFICADOR_NAO_DEFINIDO" in msgs
    assert "Por quê:" in msgs and "Você quis dizer 'total'?" in msgs
    assert "Origem na AST: nó Identificador 'totl' (2:7)" in msgs


def test_tres_tipos_de_erro_tem_rotulos_distintos(pagina):
    rotulos = {}
    for codigo, esperado in (("x = @", "LÉXICO"), ("if x > 0\n    y = 1", "SINTÁTICO"), ("y = z + 1", "SEMÂNTICO")):
        analisar(pagina, codigo)
        rotulos[esperado] = pagina.locator("#mensagens .tipo-erro").first.inner_text()
    for esperado, texto in rotulos.items():
        assert esperado in texto
    assert len(set(rotulos.values())) == 3


def test_semantica_nao_executada_com_erro_sintatico(pagina):
    analisar(pagina, "if x > 0\n    y = 1")
    assert "Semântica: não executada" in pagina.inner_text("#etapas")
    assert "não foi executada porque há um erro sintático" in pagina.inner_text("#resumo-simbolos")
    assert pagina.locator("#tabela-simbolos table").count() == 0


def test_clicar_no_simbolo_destaca_declaracao_usos_e_no(pagina):
    analisar(pagina, "conta = 1\nconta = conta + 2\nprint(conta)")
    pagina.click("#tabela-simbolos tr[data-simbolo='global:conta']")
    assert pagina.locator("#codigo-classificado .tk.declaracao").count() == 1
    assert pagina.get_attribute("#codigo-classificado .tk.declaracao", "data-pos") == "1:1"
    assert pagina.locator("#codigo-classificado .tk.ocorrencia").count() == 4   # 2 atribuições + 2 usos (inclui a declaração)
    assert pagina.locator("#ast-hierarquica .no.destacado[data-tipo='Identificador']").count() == 1


def test_clicar_no_erro_semantico_destaca_no_da_ast(pagina):
    analisar(pagina, "nome = 'Ana'\nmsg = nome + 3")
    pagina.click("#mensagens .erro-item.semantico button >> nth=0")
    no = pagina.locator("#ast-hierarquica .no.destacado")
    assert no.count() == 1 and no.get_attribute("data-tipo") == "OperacaoBinaria"
    sel = pagina.evaluate("() => { const c = document.getElementById('codigo'); return c.value.slice(c.selectionStart, c.selectionEnd); }")
    assert sel == "nome + 3"


def test_posicoes_da_tabela_de_simbolos_existem_na_tabela_de_tokens(pagina):
    analisar(pagina, "def soma(a, b):\n    return a + b\ntotal = soma(1, 2)")
    pos_tokens = set(pagina.eval_on_selector_all("#tabela-tokens tbody tr", "rs => rs.map(r => r.dataset.pos)"))
    pos_simbolos = pagina.eval_on_selector_all(
        "#tabela-simbolos tbody tr[data-simbolo]",
        "rs => rs.map(r => r.children[3].textContent + ':' + r.children[4].textContent)")
    assert len(pos_simbolos) == 4 and set(pos_simbolos) <= pos_tokens


def test_entrada_grande_nao_quebra_a_interface(pagina):
    analisar(pagina, "".join(f"v{i} = {i}\n" for i in range(400)))
    assert "Semântica: concluída" in pagina.inner_text("#etapas")
    assert pagina.locator("#tabela-simbolos tbody tr[data-simbolo]").count() == 400


# ---------------------------------------------------------------- tema, arrasto e passo a passo

def test_tema_escuro_alterna_e_fica_salvo(pagina):
    assert pagina.get_attribute("html", "data-tema") == "claro"
    pagina.click("#btnTema")
    assert pagina.get_attribute("html", "data-tema") == "escuro"
    assert pagina.get_attribute("#btnTema", "aria-pressed") == "true"
    fundo = pagina.evaluate("() => getComputedStyle(document.body).backgroundColor")
    assert fundo == "rgb(21, 23, 28)"
    pagina.reload()
    pagina.wait_for_timeout(200)
    assert pagina.get_attribute("html", "data-tema") == "escuro"
    pagina.click("#btnTema")
    assert pagina.get_attribute("html", "data-tema") == "claro"


def test_arrastar_a_arvore_grafica(pagina):
    analisar(pagina, "def dobro(n):\n    return n * 2\ntotal = dobro(3) + dobro(4)")
    pagina.click("#verGrafica")
    transf = lambda: pagina.evaluate("() => document.querySelector('#ast-grafica svg').style.transform")
    antes = transf()
    pagina.locator("#ast-grafica").scroll_into_view_if_needed()
    caixa = pagina.locator("#ast-grafica").bounding_box()
    x, y = caixa["x"] + 20, caixa["y"] + 20
    pagina.mouse.move(x, y)
    pagina.mouse.down()
    pagina.mouse.move(x + 80, y + 50, steps=5)
    pagina.mouse.up()
    depois = transf()
    assert depois != antes
    nums = lambda s: [float(v) for v in s.replace("translate(", "").replace("px", "").replace(")", "").split(",")]
    (ax, ay), (dx, dy) = nums(antes), nums(depois)
    assert round(dx - ax) == 80 and round(dy - ay) == 50
    assert pagina.locator("#no-detalhe.oculto").count() == 1          # arrastar não seleciona nó
    pagina.click("#ast-grafica g.n >> nth=0")                           # clique simples continua selecionando
    assert pagina.locator("#no-detalhe:not(.oculto)").count() == 1
    pagina.click("#panCentro")
    assert transf() != depois


def test_passo_a_passo_nao_rola_a_pagina(pagina):
    analisar(pagina, "def dobro(n):\n    return n * 2\ntotal = 0\ni = 1\nwhile i <= 3:\n    total = total + dobro(i)\n    i = i + 1")
    pagina.click("#passoIniciar")
    pagina.locator("#passoProximo").scroll_into_view_if_needed()
    pagina.evaluate("() => window.scrollBy(0, 150)")
    pagina.locator("#passoProximo").scroll_into_view_if_needed()
    inicial = pagina.evaluate("() => window.scrollY")
    assert inicial > 100
    for _ in range(5):
        pagina.click("#passoProximo")
        assert abs(pagina.evaluate("() => window.scrollY") - inicial) < 2
    assert pagina.evaluate("() => document.activeElement.id") == "passoProximo"
    assert pagina.locator("#codigo-classificado .tk.destacado").count() >= 1


# ---------------------------------------------------------------- modo desafio e montar a árvore

def _desafio(pg, codigo):
    pg.check("#modoDesafio")
    pg.fill("#codigo", codigo)
    pg.click("#btnAnalisar")
    pg.wait_for_selector("#secao-desafio:not(.oculto) fieldset.pergunta")


def _responder(pg, certas=True):
    """Marca em cada pergunta a opção certa (ou uma errada), lendo a resposta pela API, não pela página."""
    import urllib.request
    codigo = pg.input_value("#codigo")
    req = urllib.request.Request("http://localhost:5000/api/desafios", data=json.dumps({"codigo": codigo}).encode(),
                                 headers={"Content-Type": "application/json"})
    ds = json.load(urllib.request.urlopen(req))["desafios"]
    for p in ds:
        k = p["resposta"] if certas else (p["resposta"] + 1) % len(p["opcoes"])
        pg.check(f"#form-desafio input[name='{p['id']}'][value='{k}']")
    return ds


def test_modo_desafio_esconde_o_resultado_ate_responder(pagina):
    pagina.evaluate("() => localStorage.removeItem('placar')")
    _desafio(pagina, "x = 1 + 2 * 3")
    assert "aguardando" in pagina.inner_text("#etapas")
    assert "Responda ao desafio" in pagina.inner_text("#mensagens")
    assert pagina.locator("#ast-hierarquica .no").count() == 0
    perguntas = pagina.locator("#form-desafio fieldset.pergunta")
    assert perguntas.count() == 3
    assert "tem erro" in perguntas.nth(0).inner_text()


def test_modo_desafio_corrige_explica_e_soma_placar(pagina):
    pagina.evaluate("() => localStorage.removeItem('placar')")
    _desafio(pagina, "x = 1 + 2 * 3")
    pagina.click("#btnResponder")                                   # sem responder: pede para responder
    assert "Responda a todas" in pagina.inner_text("#retorno-desafio")
    ds = _responder(pagina, certas=True)
    pagina.click("#btnResponder")
    assert pagina.locator("#form-desafio .retorno.ok").count() == len(ds)
    assert f"Você acertou {len(ds)} de {len(ds)}" in pagina.inner_text("#retorno-desafio")
    assert "precedência" in pagina.inner_text("#form-desafio")       # explicação da raiz
    assert pagina.inner_text("#placar") == f"Placar: {len(ds)} de {len(ds)} acerto(s)"
    pagina.click("#btnVerResultado")
    assert "Semântica: concluída" in pagina.inner_text("#etapas")
    assert pagina.locator("#ast-hierarquica .no").count() > 0


def test_modo_desafio_marca_resposta_errada(pagina):
    _desafio(pagina, "nome = 'Ana'\nidade = 20\nmsg = nome + idade")
    ds = _responder(pagina, certas=False)
    pagina.click("#btnResponder")
    assert pagina.locator("#form-desafio label.errada").count() == len(ds)
    assert pagina.locator("#form-desafio label.certa").count() == len(ds)
    assert "Erro semântico" in pagina.inner_text("#form-desafio label.certa >> nth=0")


def test_sem_modo_desafio_o_fluxo_normal_continua(pagina):
    analisar(pagina, "x = 1")
    assert pagina.locator("#secao-desafio.oculto").count() == 1


def _peca(pg, lexema, coluna):
    return f"#pecas .peca[title='coluna {coluna} da expressão']:has-text('{lexema}')"


def _montar(pg, expr):
    pg.fill("#exprMontar", expr)
    pg.click("#btnMontar")
    pg.wait_for_selector("#montar-area:not(.oculto) #pecas .peca")


def _colocar(pg, lexema, coluna, vaga_indice=0):
    pg.click(_peca(pg, lexema, coluna))
    pg.click(f"#montagem .vaga >> nth={vaga_indice}")


def test_montar_arvore_correta_com_cliques(pagina):
    _montar(pagina, "1 + 2 * 3")
    assert pagina.locator("#pecas .peca").count() == 5
    _colocar(pagina, "+", 3)          # raiz
    _colocar(pagina, "1", 1)          # esquerda do +
    _colocar(pagina, "*", 7)          # direita do +
    _colocar(pagina, "2", 5)
    _colocar(pagina, "3", 9)
    assert "Todas as peças foram usadas" in pagina.inner_text("#pecas")
    pagina.click("#btnVerificar")
    assert "Árvore correta" in pagina.inner_text("#montar-retorno")
    assert pagina.locator("#montagem .no-montado.certo").count() == 5


def test_montar_arvore_com_raiz_errada(pagina):
    _montar(pagina, "1 + 2 * 3")
    _colocar(pagina, "*", 7)
    pagina.click("#btnVerificar")
    texto = pagina.inner_text("#montar-retorno")
    assert "A raiz ainda não está certa" in texto
    assert pagina.locator("#montagem .no-montado.errado").count() == 1
    pagina.click("#btnDica")
    assert "a raiz é + (coluna 3)" in pagina.inner_text("#montar-retorno")


def test_montar_associatividade_distingue_os_dois_menos(pagina):
    _montar(pagina, "10 - 3 - 2")
    _colocar(pagina, "-", 4)          # primeiro '-' na raiz: errado
    pagina.click("#btnVerificar")
    assert pagina.locator("#montagem > li > .no-montado.errado").count() == 1
    pagina.click("#btnRecomecar")
    _colocar(pagina, "-", 8)          # segundo '-' na raiz: certo
    pagina.click("#btnVerificar")
    assert pagina.locator("#montagem > li > .no-montado.certo").count() == 1


def test_montar_mostrar_resposta_e_arrastar(pagina):
    _montar(pagina, "(1 + 2) * 3")
    assert pagina.locator("#pecas .peca").count() == 5          # parênteses não viram peças
    pagina.drag_and_drop(_peca(pagina, "*", 9), "#montagem .vaga >> nth=0")
    assert pagina.locator("#montagem .no-montado").count() == 1
    pagina.click("#btnResposta")
    pagina.click("#btnVerificar")
    assert "Árvore correta" in pagina.inner_text("#montar-retorno")


def test_montar_expressao_nao_suportada_ou_invalida(pagina):
    pagina.fill("#exprMontar", "f(1) + 2")
    pagina.click("#btnMontar")
    pagina.wait_for_timeout(300)
    assert "chamadas de função" in pagina.inner_text("#montar-retorno")
    pagina.fill("#exprMontar", "1 + * 2")
    pagina.click("#btnMontar")
    pagina.wait_for_timeout(300)
    assert "não é válida" in pagina.inner_text("#montar-retorno")


def test_montar_usa_expressao_do_codigo(pagina):
    analisar(pagina, "total = 0\nmedia = (a + b) / 2")
    pagina.click("#exprDoCodigo")
    pagina.wait_for_selector("#montar-area:not(.oculto) #pecas .peca")
    assert pagina.input_value("#exprMontar") == "(a + b) / 2"
    assert pagina.locator("#pecas .peca").count() == 5
