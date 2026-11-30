"""Modo desafio: perguntas geradas a partir da análise REAL do código.

O estudante responde ANTES de ver o resultado (previsão), e a ferramenta corrige
na hora com uma explicação. Isso coloca o estudante no nível "responder" da
taxonomia de engajamento de Naps et al. (2003), em vez de só "ver".

As perguntas são montadas a partir do resultado do scanner, do parser e do
analisador semântico; a resposta certa é sempre a do compilador do projeto.
A ordem das opções é embaralhada de forma determinística (a semente é o próprio
código), para que o mesmo código gere sempre o mesmo desafio.
"""

import random
import zlib

from analisador import REGRAS

MAX_PERGUNTAS = 3
_PRECEDENCIA = {"+": 1, "-": 1, "*": 2, "/": 2}


def _pergunta(tipo, enunciado, opcoes, correta, explicacao, foco=None, rnd=None):
    opcoes = list(dict.fromkeys(opcoes))          # sem repetições, mantendo a ordem
    if rnd is not None:
        rnd.shuffle(opcoes)
    return {
        "tipo": tipo,
        "enunciado": enunciado,
        "opcoes": opcoes,
        "resposta": opcoes.index(correta),
        "explicacao": explicacao,
        "foco": foco,
    }


def _nos(no):
    yield no
    for f in no["filhos"]:
        yield from _nos(f)


def _msg(erro):
    """Mensagem sem o prefixo 'Erro semântico na linha X, coluna Y:' (a posição já é citada na explicação)."""
    m = erro["mensagem"]
    for prefixo in ("Erro semântico", "Aviso semântico"):
        if m.startswith(prefixo) and ": " in m:
            m = m.split(": ", 1)[1]
            return m[0].upper() + m[1:]
    return m


def _primeiro_erro(analise):
    if analise["lexico"]["erros"]:
        return "Erro léxico", analise["lexico"]["erros"][0]
    if analise["sintatico"]["erros"]:
        return "Erro sintático", analise["sintatico"]["erros"][0]
    if analise["semantico"]["erros"]:
        return "Erro semântico", analise["semantico"]["erros"][0]
    return "Não tem erros", None


# ------------------------------------------------------------------ geradores
def pergunta_fase(analise, rnd):
    resposta, erro = _primeiro_erro(analise)
    explicacoes = {
        "Erro léxico": "O scanner encontrou um trecho que não forma nenhum token válido. Por isso o parser e a "
                       "análise semântica nem chegam a ser executados.",
        "Erro sintático": "Todos os tokens são válidos, mas a sequência não segue a gramática. Sem uma árvore "
                          "completa, a análise semântica não é executada.",
        "Erro semântico": "Os tokens e a estrutura estão corretos (o parser montou a árvore), mas o programa viola "
                          "uma regra de significado da linguagem.",
        "Não tem erros": "O código passou pelas três análises: léxica, sintática e semântica.",
    }
    texto = explicacoes[resposta]
    if erro:
        texto += f" Primeiro erro: linha {erro['linha']}, coluna {erro['coluna']} — {_msg(erro)}"
    if resposta == "Não tem erros" and analise["semantico"]["avisos"]:
        texto += " (Há avisos semânticos, mas eles não impedem o programa de ser aceito.)"
    return _pergunta("fase",
                     "Antes de ver o resultado: este código tem erro? Se tiver, de que tipo é o primeiro erro?",
                     ["Não tem erros", "Erro léxico", "Erro sintático", "Erro semântico"], resposta, texto,
                     foco={"linha": erro["linha"], "coluna": erro["coluna"]} if erro else None)


def pergunta_linha_erro(analise, codigo, rnd):
    _, erro = _primeiro_erro(analise)
    if erro is None:
        return None
    linhas = [i + 1 for i, l in enumerate(codigo.split("\n")) if l.strip()]
    if len(linhas) < 2:
        return None
    certa = erro["linha"]
    vizinhas = sorted(linhas, key=lambda n: (abs(n - certa), n))[:4]
    if certa not in vizinhas:
        vizinhas = [certa] + vizinhas[:3]
    return _pergunta("linha_erro", "Em que linha está o primeiro erro que o compilador vai apontar?",
                     [f"Linha {n}" for n in sorted(vizinhas)], f"Linha {certa}",
                     f"O primeiro erro está na linha {certa}, coluna {erro['coluna']}: {_msg(erro)}",
                     foco={"linha": certa, "coluna": erro["coluna"]})


def pergunta_regra(analise, rnd):
    erros = analise["semantico"]["erros"]
    if not erros:
        return None
    e = erros[0]
    outras = [r["titulo"] for c, r in REGRAS.items() if c != e["regra"] and r["gravidade"] == "erro"]
    distratores = random.Random(e["regra"]).sample(outras, 3)
    return _pergunta("regra", f"Qual regra semântica o código viola na linha {e['linha']}?",
                     [e["titulo"]] + distratores, e["titulo"],
                     f"{e['titulo']}: {e['explicacao']} Como corrigir: {e['dica']}",
                     foco={"linha": e["linha"], "coluna": e["coluna"]}, rnd=rnd)


def _explicar_raiz(raiz, operadores):
    op = raiz["valor"]
    if raiz["tipo"] == "OperacaoRelacional":
        return (f"A comparação '{op}' tem a menor precedência: ela é feita por último, depois das contas dos dois "
                f"lados, por isso fica na raiz.")
    outros = [o for o in operadores if o is not raiz]
    prec = lambda o: _PRECEDENCIA.get(o["valor"], 0)
    a_direita = any((o["linha"], o["coluna"]) > (raiz["linha"], raiz["coluna"]) for o in outros if prec(o) == prec(raiz))
    if any(prec(o) > prec(raiz) for o in outros) and not any(prec(o) < prec(raiz) for o in outros) and not a_direita:
        return (f"'*' e '/' têm precedência maior que '+' e '-', então são calculados antes e ficam mais fundos na "
                f"árvore. A raiz é a operação feita por último: '{op}'.")
    if any(prec(o) < prec(raiz) for o in outros) or a_direita:
        return (f"Os parênteses forçam o que está dentro deles a ser calculado antes, então esse trecho fica mais "
                f"fundo (parênteses não viram nós). A operação feita por último é '{op}', na coluna "
                f"{raiz['coluna']}, que fica na raiz.")
    return (f"Operadores de mesma precedência associam à esquerda: em 'a {op} b {op} c', primeiro se calcula "
            f"'a {op} b'. A operação feita por último é a mais à direita (coluna {raiz['coluna']}), que fica na "
            f"raiz.")


def pergunta_raiz(analise, rnd):
    ast = analise["ast"]
    if not ast:
        return None
    for cmd in _nos(ast):
        if cmd["tipo"] != "Atribuicao":
            continue
        rhs = cmd["filhos"][1]
        operadores = [n for n in _nos(rhs) if n["tipo"] in ("OperacaoBinaria", "OperacaoRelacional")]
        if len(operadores) < 2 or rhs not in operadores:
            continue
        rotulo = lambda n: f"'{n['valor']}' (coluna {n['coluna']})"
        operadores.sort(key=lambda n: (n["linha"], n["coluna"]))
        return _pergunta("raiz",
                         f"Na linha {cmd['linha']}, qual operador fica na RAIZ da expressão do lado direito do '='?",
                         [rotulo(n) for n in operadores], rotulo(rhs), _explicar_raiz(rhs, operadores),
                         foco={"linha": rhs["linha"], "coluna": rhs["coluna"]})
    return None


def pergunta_tokens(analise, codigo, rnd):
    por_linha = {}
    for t in analise["tokens"]:
        por_linha.setdefault(t["linha"], []).append(t)
    candidatas = [(n, ts) for n, ts in sorted(por_linha.items()) if 3 <= len(ts) <= 12]
    if not candidatas:
        return None
    n, ts = candidatas[0]
    certa = len(ts)
    opcoes = sorted({certa, certa - 1, certa + 1, certa + 2})
    lexemas = " · ".join(t["lexema"] for t in ts)
    return _pergunta("tokens", f"Quantos tokens o scanner produz na linha {n}?",
                     [str(o) for o in opcoes], str(certa),
                     f"São {certa} tokens: {lexemas}. Espaços e comentários são descartados, e operadores de dois "
                     f"caracteres, como '>=', formam um único token.",
                     foco={"linha": n, "coluna": ts[0]["coluna"]})


def pergunta_escopo(analise, rnd):
    sem = analise["semantico"]
    if not sem["executado"] or len(sem["escopos"]) < 2:
        return None
    alvo = next((s for s in sem["tabelaSimbolos"] if s["escopo"] != "global"), None)
    if alvo is None:
        return None
    nomes = [e["nome"] for e in sem["escopos"]]
    explicacao = (f"'{alvo['nome']}' é {'um parâmetro' if alvo['categoria'] == 'parametro' else 'uma variável local'}"
                  f" da função '{alvo['escopo']}'. Em Python, só o 'def' cria um novo escopo; if e while não criam.")
    if alvo.get("sombreia"):
        explicacao += f" Ele esconde o '{alvo['nome']}' do escopo {alvo['sombreia']} dentro da função."
    return _pergunta("escopo",
                     f"Em qual escopo fica o símbolo '{alvo['nome']}' declarado na linha {alvo['linha']}, "
                     f"coluna {alvo['coluna']}?", nomes, alvo["escopo"], explicacao,
                     foco={"linha": alvo["linha"], "coluna": alvo["coluna"]}, rnd=rnd)


def pergunta_tipo(analise, rnd):
    sem = analise["semantico"]
    if not sem["executado"]:
        return None
    alvo = next((s for s in sem["tabelaSimbolos"] if s["categoria"] == "variavel"
                 and s["tipo"] in ("int", "float", "str", "bool")), None)
    if alvo is None:
        return None
    return _pergunta("tipo", f"Qual tipo o analisador semântico infere para a variável '{alvo['nome']}'?",
                     ["int", "float", "str", "bool", "desconhecido"], alvo["tipo"],
                     f"Python não declara tipos: o analisador infere pelo valor atribuído na linha {alvo['linha']}. "
                     f"Inteiro sem ponto é int, com ponto é float, entre aspas é str, True/False é bool, e uma "
                     f"divisão '/' sempre resulta em float.",
                     foco={"linha": alvo["linha"], "coluna": alvo["coluna"]})


def gerar_desafios(analise, codigo, maximo=MAX_PERGUNTAS):
    """Retorna até ``maximo`` perguntas sobre o código, a primeira sempre sobre o tipo de erro."""
    rnd = random.Random(zlib.crc32(codigo.encode("utf-8")))
    _, erro = _primeiro_erro(analise)
    if erro is not None:
        geradores = [lambda: pergunta_linha_erro(analise, codigo, rnd), lambda: pergunta_regra(analise, rnd),
                     lambda: pergunta_raiz(analise, rnd), lambda: pergunta_tokens(analise, codigo, rnd)]
    else:
        geradores = [lambda: pergunta_raiz(analise, rnd), lambda: pergunta_escopo(analise, rnd),
                     lambda: pergunta_tipo(analise, rnd), lambda: pergunta_tokens(analise, codigo, rnd)]
    perguntas = [pergunta_fase(analise, rnd)]
    for g in geradores:
        if len(perguntas) >= maximo:
            break
        p = g()
        if p is not None:
            perguntas.append(p)
    for i, p in enumerate(perguntas):
        p["id"] = f"q{i + 1}"
    return perguntas
