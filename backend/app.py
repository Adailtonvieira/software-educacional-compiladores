from flask import Flask, request, jsonify
from flask_cors import CORS

import logging

from analisador import (analisar_lexico, analisar_sintatico, analisar_semantico, GRAMATICA, SIMBOLO_INICIAL,
                        REGRAS, EMBUTIDAS)
from analisador.lexico import TOKEN_TYPES, PALAVRAS_RESERVADAS
import ia
from desafios import gerar_desafios

app = Flask(__name__)
CORS(app)

# Logs visíveis (Etapa 5): um resumo por análise no console do backend (docker compose logs -f backend).
# Nunca registram o código do estudante, apenas tamanhos, contagens e regras violadas.
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
log = logging.getLogger("analisador")

MAX_CARACTERES = 5000

__all__ = ["app", "analisar", "analisar_lexico", "analisar_sintatico", "MAX_CARACTERES"]

# Correspondência entre os terminais da gramática e as categorias de token do scanner.
TERMINAIS = {
    "IDENTIFICADOR": "IDENTIFICADOR",
    "LITERAL_INTEIRO": "LITERAL_INTEIRO",
    "LITERAL_REAL": "LITERAL_REAL",
    "LITERAL_STRING": "LITERAL_STRING",
    **{f'"{p}"': "PALAVRA_RESERVADA" for p in PALAVRAS_RESERVADAS if p != "for"},
    **{f'"{o}"': "OPERADOR" for o in ("=", "+", "-", "*", "/", "==", "!=", "<", ">", "<=", ">=")},
    **{f'"{d}"': "DELIMITADOR" for d in ("(", ")", ":", ",")},
    "NOVA_LINHA": "estrutural (fim de linha com comando)",
    "INDENTACAO": "estrutural (aumento do recuo)",
    "DEDENTACAO": "estrutural (redução do recuo)",
    "FIM_DE_ARQUIVO": "estrutural (fim do código)",
}


def analisar(codigo):
    """Executa o pipeline: scanner -> parser -> analisador semântico.

    Decisões de projeto:
    - se houver erro léxico, o parser NÃO é executado, porque a sequência de
      tokens está incompleta e geraria erros sintáticos em cascata;
    - se houver erro léxico ou sintático, a análise semântica NÃO é executada,
      porque uma AST ausente ou incompleta produziria diagnósticos sem sentido.
    Os campos ``sucesso`` e ``erros`` do topo mantêm o significado das Etapas 3
    e 4 (léxico + sintático); o resultado semântico fica no bloco ``semantico``.
    """
    tokens, erros_lexicos = analisar_lexico(codigo)
    executar_parser = not erros_lexicos
    ast, erros_sintaticos, consumidos = None, [], []
    if executar_parser:
        ast, erros_sintaticos, consumidos = analisar_sintatico(codigo, tokens, detalhes=True)

    executar_semantica = executar_parser and not erros_sintaticos
    tabela, escopos, erros_semanticos, avisos = [], [], [], []
    if executar_semantica:
        tabela, escopos, erros_semanticos, avisos = analisar_semantico(ast, tokens)
    if not executar_parser:
        motivo_sem = "A análise semântica não foi executada porque há erros léxicos."
    elif erros_sintaticos:
        motivo_sem = "A análise semântica não foi executada porque há um erro sintático."
    else:
        motivo_sem = None

    etapas = {
        "lexica": "erro" if erros_lexicos else "ok",
        "sintatica": ("erro" if erros_sintaticos else "ok") if executar_parser else "nao_executada",
        "semantica": ("erro" if erros_semanticos else "ok") if executar_semantica else "nao_executada",
    }
    log.info("análise: %d caracteres, %d tokens | léxica=%s sintática=%s semântica=%s | símbolos=%d "
             "erros semânticos=%s avisos=%d", len(codigo), len(tokens), etapas["lexica"], etapas["sintatica"],
             etapas["semantica"], len(tabela), [e["regra"] for e in erros_semanticos] or 0, len(avisos))
    return {
        # Campos da Etapa 3 (preservados para compatibilidade)
        "sucesso": not erros_lexicos and not erros_sintaticos,
        "tokens": tokens,
        "erros": erros_lexicos + erros_sintaticos,
        # Campos da Etapa 4
        "ast": ast,
        "etapas": etapas,
        "lexico": {"sucesso": not erros_lexicos, "tokens": tokens, "erros": erros_lexicos},
        "sintatico": {
            "executado": executar_parser,
            "sucesso": executar_parser and not erros_sintaticos,
            "ast": ast,
            "erros": erros_sintaticos,
            "tokens_consumidos": len(consumidos),
            "motivo": None if executar_parser else
                      "A análise sintática não foi executada porque há erros léxicos.",
        },
        # Campos da Etapa 5
        "semantico": {
            "executado": executar_semantica,
            "sucesso": executar_semantica and not erros_semanticos,
            "tabelaSimbolos": tabela,
            "escopos": escopos,
            "erros": erros_semanticos,
            "avisos": avisos,
            "motivo": motivo_sem,
        },
        "sucesso_total": executar_semantica and not erros_semanticos,
    }


def _codigo_da_requisicao():
    """Valida o corpo {"codigo": "..."}. Retorna (codigo, None) ou (None, resposta_de_erro)."""
    if not request.is_json:
        return None, (jsonify({"erro": "Formato inválido."}), 400)
    dados = request.get_json(silent=True) or {}
    codigo = dados.get('codigo', '')
    if not isinstance(codigo, str):
        return None, (jsonify({"erro": "O campo 'codigo' deve ser um texto."}), 400)
    if not codigo or codigo.strip() == '':
        return None, (jsonify({"erro": "O código não pode estar vazio."}), 400)
    if len(codigo) > MAX_CARACTERES:
        return None, (jsonify({"erro": f"O código excede o limite de {MAX_CARACTERES} caracteres "
                                       f"({len(codigo)} enviados)."}), 400)
    return codigo, None


ERRO_INTERNO = "Erro interno ao analisar o código. Tente novamente ou simplifique o programa."


@app.route('/api/analisar', methods=['POST'])
def analisar_codigo():
    codigo, erro = _codigo_da_requisicao()
    if erro:
        return erro
    try:
        return jsonify(analisar(codigo)), 200
    except Exception:  # nunca expor detalhes internos ao estudante
        log.exception("Falha inesperada na análise (%d caracteres)", len(codigo))
        return jsonify({"erro": ERRO_INTERNO}), 500


@app.route('/api/desafios', methods=['POST'])
def desafios_do_codigo():
    """Modo desafio: perguntas sobre o código (respondidas ANTES de ver o resultado) + a análise completa."""
    codigo, erro = _codigo_da_requisicao()
    if erro:
        return erro
    try:
        analise = analisar(codigo)
        perguntas = gerar_desafios(analise, codigo)
    except Exception:
        log.exception("Falha inesperada ao gerar desafios (%d caracteres)", len(codigo))
        return jsonify({"erro": ERRO_INTERNO}), 500
    log.info("desafio: %d pergunta(s): %s", len(perguntas), [p["tipo"] for p in perguntas])
    return jsonify({"desafios": perguntas, "analise": analise}), 200


@app.route('/api/gramatica', methods=['GET'])
def gramatica():
    """Gramática usada pelo parser (fonte única para a interface e a documentação)."""
    return jsonify({
        "simbolo_inicial": SIMBOLO_INICIAL,
        "producoes": GRAMATICA,
        "nao_terminais": list(GRAMATICA),
        "terminais": TERMINAIS,
        "categorias_lexicas": [nome for nome, _ in TOKEN_TYPES],
    }), 200


@app.route('/api/semantica/regras', methods=['GET'])
def regras_semanticas():
    """Catálogo das regras semânticas verificadas e das funções embutidas aceitas."""
    return jsonify({
        "regras": [{"codigo": c, **r} for c, r in REGRAS.items()],
        "embutidas": [{"nome": n, "min_args": a, "max_args": b, "retorno": r} for n, (a, b, r) in EMBUTIDAS.items()],
    }), 200


# ---------------------------------------------------------------- assistente de IA (opcional)

@app.route('/api/ia/status', methods=['GET'])
def ia_status():
    return jsonify(ia.status()), 200


@app.route('/api/ia/aquecer', methods=['POST'])
def ia_aquecer():
    """Carrega o modelo na memória antes da primeira pergunta (em segundo plano)."""
    return jsonify({"iniciado": ia.aquecer()}), 202


@app.route('/api/ia/explicar', methods=['POST'])
def ia_explicar():
    """Explicação didática gerada pelo Ollama a partir da análise REAL do código.

    Corpo: {"tipo": "no"|"erro"|"token"|"erro_semantico"|"simbolo"|"pergunta", "codigo": "...",
            "caminho": [índices dos filhos a partir da raiz] (tipo "no"),
            "indice": posição na lista de erros, de tokens, de diagnósticos semânticos
                      (erros seguidos de avisos) ou da tabela de símbolos,
            "pergunta": "..." (opcional, obrigatória no tipo "pergunta")}
    """
    if not request.is_json:
        return jsonify({"erro": "Formato inválido."}), 400
    dados = request.get_json(silent=True) or {}
    tipo = dados.get("tipo")
    codigo = dados.get("codigo") or ""
    if not isinstance(codigo, str) or len(codigo) > MAX_CARACTERES:
        return jsonify({"erro": f"O código deve ser um texto de até {MAX_CARACTERES} caracteres."}), 400
    if tipo != "pergunta" and not codigo.strip():
        return jsonify({"erro": "Analise um código antes de pedir uma explicação."}), 400
    try:
        analise = analisar(codigo) if codigo.strip() else None
        mensagens, pergunta = ia.montar_mensagens(tipo, dados.get("pergunta"), codigo, analise,
                                                  caminho=dados.get("caminho"), indice=dados.get("indice"))
        texto, modelo = ia.explicar(mensagens)
    except ia.ErroIA as e:
        return jsonify({"erro": e.mensagem}), e.status
    return jsonify({"explicacao": texto, "modelo": modelo, "pergunta": pergunta, "gerado_por_ia": True}), 200


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
