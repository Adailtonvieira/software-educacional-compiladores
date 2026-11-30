"""Análise semântica e tabela de símbolos — Etapa 5.

Estratégia: percorrimento da AST (tree walk) em DUAS PASSADAS por escopo.

1. **Coleta** (``_coletar``): para cada escopo (módulo e cada função), registra
   os nomes que pertencem a ele. Em Python, um nome é local a uma função se
   recebe valor em QUALQUER ponto do corpo (atribuição, ``def`` ou parâmetro).
   Essa passada é necessária porque a regra de escopo do Python depende do
   corpo inteiro, e não só do que vem antes.
2. **Verificação** (``_comando``/``_expressao``): percorre os comandos na ordem
   do código, mantendo em cada escopo o conjunto de nomes que já receberam
   valor, inferindo tipos simples e aplicando as regras do catálogo ``REGRAS``.

Escopos: Python não cria escopo para ``if``/``while`` (só para funções). A
busca de um nome vai do escopo mais interno para o mais externo e, por fim,
para as funções embutidas (``EMBUTIDAS``).

Decisões para evitar erros em cascata:
- um nome não definido é relatado uma única vez por escopo;
- expressões com erro ou de tipo desconhecido recebem o tipo ``desconhecido``,
  e nenhuma regra de tipos é aplicada a elas.

O módulo não executa o programa: tudo é decidido olhando a AST.
"""

from difflib import get_close_matches

DESCONHECIDO = "desconhecido"
FUNCAO = "função"
NUMERICOS = ("int", "float", "bool")

# Catálogo de regras: código -> título e regra da linguagem (texto exibido ao estudante).
REGRAS = {
    "IDENTIFICADOR_NAO_DEFINIDO": {
        "titulo": "Nome não definido",
        "gravidade": "erro",
        "explicacao": "Em Python, uma variável só existe depois de receber um valor com '='. Usar um nome que não "
                      "recebeu valor em nenhum escopo visível (função atual, escopos externos ou funções embutidas) "
                      "gera NameError.",
    },
    "USO_ANTES_DA_ATRIBUICAO": {
        "titulo": "Variável usada antes de receber valor",
        "gravidade": "erro",
        "explicacao": "Os comandos são executados de cima para baixo: uma variável só pode ser lida depois da "
                      "primeira atribuição que lhe dá valor.",
    },
    "LOCAL_USADA_ANTES_DA_ATRIBUICAO": {
        "titulo": "Variável local usada antes de receber valor",
        "gravidade": "erro",
        "explicacao": "Em Python, se um nome recebe valor em qualquer ponto de uma função, ele é LOCAL na função "
                      "inteira, mesmo antes da atribuição. Lê-lo antes disso gera UnboundLocalError, ainda que exista "
                      "uma variável global com o mesmo nome.",
    },
    "FUNCAO_NAO_DEFINIDA": {
        "titulo": "Função não definida",
        "gravidade": "erro",
        "explicacao": "Toda função chamada precisa ter sido definida com 'def' (ou ser uma função embutida, como "
                      "print). Chamar um nome inexistente gera NameError.",
    },
    "FUNCAO_USADA_ANTES_DA_DEFINICAO": {
        "titulo": "Função chamada antes do 'def'",
        "gravidade": "erro",
        "explicacao": "O 'def' é um comando: a função só passa a existir quando a linha do 'def' é executada. No "
                      "nível do módulo, chamá-la antes disso gera NameError.",
    },
    "NAO_E_FUNCAO": {
        "titulo": "Chamada de algo que não é função",
        "gravidade": "erro",
        "explicacao": "Só funções podem ser chamadas com parênteses. Chamar um número, um texto ou um valor lógico "
                      "gera TypeError ('object is not callable').",
    },
    "NUMERO_DE_ARGUMENTOS": {
        "titulo": "Número de argumentos incompatível",
        "gravidade": "erro",
        "explicacao": "Uma chamada deve passar exatamente um argumento para cada parâmetro da função (esta versão "
                      "não tem parâmetros opcionais). Caso contrário, ocorre TypeError.",
    },
    "PARAMETRO_DUPLICADO": {
        "titulo": "Parâmetro repetido",
        "gravidade": "erro",
        "explicacao": "Os parâmetros de uma função formam um escopo; o mesmo nome não pode ser declarado duas vezes "
                      "nele. Em Python isso é um SyntaxError detectado antes da execução.",
    },
    "RETORNO_FORA_DE_FUNCAO": {
        "titulo": "'return' fora de função",
        "gravidade": "erro",
        "explicacao": "'return' encerra uma função e devolve um valor a quem a chamou; por isso só pode aparecer "
                      "dentro do corpo de um 'def'.",
    },
    "TIPOS_INCOMPATIVEIS": {
        "titulo": "Tipos incompatíveis na operação",
        "gravidade": "erro",
        "explicacao": "Cada operador aceita só certas combinações de tipos: + soma números ou junta dois textos; "
                      "- e / só valem para números; * multiplica números ou repete um texto por um inteiro; <, >, <= "
                      "e >= comparam números entre si ou textos entre si. Outras combinações geram TypeError.",
    },
    "DIVISAO_POR_ZERO": {
        "titulo": "Divisão por zero",
        "gravidade": "erro",
        "explicacao": "A divisão por zero não tem resultado definido; em Python ela gera ZeroDivisionError.",
    },
    "REDEFINICAO_DE_FUNCAO": {
        "titulo": "Função redefinida ou sobrescrita",
        "gravidade": "aviso",
        "explicacao": "Python permite dar outro valor a um nome que já era uma função, mas a definição anterior é "
                      "perdida sem aviso. Isso costuma ser um engano.",
    },
    "NOME_EMBUTIDO_SOBRESCRITO": {
        "titulo": "Função embutida sobrescrita",
        "gravidade": "aviso",
        "explicacao": "Dar valor a um nome embutido (como print ou len) esconde a função original no restante do "
                      "escopo.",
    },
}

# Funções embutidas aceitas: (mínimo de argumentos, máximo ou None, tipo de retorno).
EMBUTIDAS = {
    "print": (0, None, "None"),
    "input": (0, 1, "str"),
    "int": (0, 1, "int"),
    "float": (0, 1, "float"),
    "str": (0, 1, "str"),
    "bool": (0, 1, "bool"),
    "len": (1, 1, "int"),
    "abs": (1, 1, DESCONHECIDO),
}

_TIPO_LITERAL = {"LiteralInteiro": "int", "LiteralReal": "float", "LiteralTexto": "str", "LiteralLogico": "bool"}


def _pos(no):
    return {"linha": no["linha"], "coluna": no["coluna"]}


class Simbolo:
    def __init__(self, nome, categoria, escopo, no, linha, coluna):
        self.nome = nome
        self.categoria = categoria          # variavel | parametro | funcao
        self.escopo = escopo
        self.no = no                        # nó da AST que declarou o símbolo
        self.linha, self.coluna = linha, coluna
        self.tipos = []                     # tipos atribuídos, na ordem
        self.atribuicoes = []
        self.usos = []
        self.parametros = []
        self.tipo_retorno = None
        self.sombreia = None                # escopo externo cujo símbolo é escondido

    def tipo_atual(self):
        if self.categoria == "funcao" and not self.tipos:
            return FUNCAO
        distintos = set(self.tipos)
        return self.tipos[-1] if len(distintos) == 1 else DESCONHECIDO

    def para_dict(self):
        if self.categoria == "funcao":
            tipo = FUNCAO
        elif self.categoria == "parametro":
            tipo = DESCONHECIDO
        else:
            vistos = []
            for t in self.tipos:
                if t not in vistos:
                    vistos.append(t)
            tipo = " | ".join(vistos) if vistos else DESCONHECIDO
        d = {
            "nome": self.nome,
            "categoria": self.categoria,
            "tipo": tipo,
            "escopo": self.escopo.nome,
            "linha": self.linha,
            "coluna": self.coluna,
            "inicializado": True,           # em Python, declarar = atribuir um valor
            "usado": bool(self.usos),
            "usos": self.usos,
            "atribuicoes": self.atribuicoes,
            "sombreia": self.sombreia,
            "no": {"tipo": self.no["tipo"], "linha": self.no["linha"], "coluna": self.no["coluna"]},
        }
        if self.categoria == "funcao":
            d["parametros"] = self.parametros
            d["aridade"] = len(self.parametros)
            d["tipo_retorno"] = self.tipo_retorno or DESCONHECIDO
        return d


class Escopo:
    def __init__(self, nome, tipo, pai=None, linha=1):
        self.nome = nome
        self.tipo = tipo                    # global | funcao
        self.pai = pai
        self.linha = linha
        self.simbolos = {}                  # nome -> Simbolo (preenchido na coleta)
        self.definidos = set()              # nomes que já receberam valor (na ordem do código)
        self.reportados = set()
        self.retornos = []

    def busca_externa(self, nome):
        e = self.pai
        while e is not None:
            if nome in e.simbolos:
                return e.simbolos[nome]
            e = e.pai
        return None

    def visiveis(self):
        nomes, e = set(), self
        while e is not None:
            nomes |= set(e.simbolos)
            e = e.pai
        return nomes | set(EMBUTIDAS)


class AnalisadorSemantico:
    def __init__(self, tokens=None):
        self.escopos = []
        self.erros = []
        # Posição do nome de cada função: o token IDENTIFICADOR logo após o 'def'.
        # (A AST da Etapa 4 guarda a posição do 'def'; ela não foi alterada.)
        self._nome_funcao = {}
        tokens = tokens or []
        for i, tok in enumerate(tokens[:-1]):
            if tok["tipo"] == "PALAVRA_RESERVADA" and tok["lexema"] == "def" and tokens[i + 1]["tipo"] == "IDENTIFICADOR":
                self._nome_funcao[(tok["linha"], tok["coluna"])] = {"linha": tokens[i + 1]["linha"],
                                                                     "coluna": tokens[i + 1]["coluna"]}

    def _pos_nome(self, cmd):
        return self._nome_funcao.get((cmd["linha"], cmd["coluna"]), _pos(cmd))

    # ------------------------------------------------------------ utilidades
    def _novo_escopo(self, nome, tipo, pai, linha):
        e = Escopo(nome, tipo, pai, linha)
        self.escopos.append(e)
        return e

    def _diagnostico(self, regra, no, mensagem, dica, escopo, lexema=None):
        info = REGRAS[regra]
        lexema = lexema if lexema is not None else (no.get("valor") or "")
        self.erros.append({
            "tipo": "ERRO_SEMANTICO" if info["gravidade"] == "erro" else "AVISO_SEMANTICO",
            "gravidade": info["gravidade"],
            "regra": regra,
            "titulo": info["titulo"],
            "lexema": lexema,
            "linha": no["linha"],
            "coluna": no["coluna"],
            "inicio": no.get("inicio", _pos(no)),
            "fim": no.get("fim", _pos(no)),
            "mensagem": f"{'Erro' if info['gravidade'] == 'erro' else 'Aviso'} semântico na linha {no['linha']}, "
                        f"coluna {no['coluna']}: {mensagem}",
            "explicacao": info["explicacao"],
            "dica": dica,
            "escopo": escopo.nome,
            "no": {"tipo": no["tipo"], "valor": no.get("valor"), "linha": no["linha"], "coluna": no["coluna"]},
        })

    def _sugestao(self, nome, escopo):
        parecidos = get_close_matches(nome, sorted(escopo.visiveis() - {nome}), n=1, cutoff=0.7)
        return f" Você quis dizer '{parecidos[0]}'?" if parecidos else ""

    # ------------------------------------------------------------ passada 1: coleta
    def _coletar(self, comandos, escopo):
        for cmd in comandos:
            t = cmd["tipo"]
            if t == "Atribuicao":
                alvo = cmd["filhos"][0]
                if alvo["valor"] not in escopo.simbolos:
                    escopo.simbolos[alvo["valor"]] = Simbolo(alvo["valor"], "variavel", escopo, alvo,
                                                             alvo["linha"], alvo["coluna"])
            elif t == "Funcao":
                if cmd["valor"] not in escopo.simbolos:
                    pos = self._pos_nome(cmd)
                    s = Simbolo(cmd["valor"], "funcao", escopo, cmd, pos["linha"], pos["coluna"])
                    s.parametros = [p["valor"] for p in cmd["filhos"][0]["filhos"]]
                    escopo.simbolos[cmd["valor"]] = s
            elif t in ("Se", "Enquanto"):
                for bloco in cmd["filhos"][1:]:
                    self._coletar(bloco["filhos"], escopo)

    # ------------------------------------------------------------ passada 2: verificação
    def analisar(self, ast):
        glob = self._novo_escopo("global", "global", None, 1)
        self._coletar(ast["filhos"], glob)
        for cmd in ast["filhos"]:
            self._comando(cmd, glob)
        return self._resultado()

    def _comandos(self, comandos, escopo):
        for c in comandos:
            self._comando(c, escopo)

    def _comando(self, cmd, escopo):
        t = cmd["tipo"]
        if t == "Atribuicao":
            alvo, valor = cmd["filhos"]
            tipo = self._expressao(valor, escopo)
            self._atribuir(alvo, tipo, escopo)
        elif t == "Funcao":
            self._funcao(cmd, escopo)
        elif t == "Se":
            self._expressao(cmd["filhos"][0], escopo)
            for bloco in cmd["filhos"][1:]:
                self._comandos(bloco["filhos"], escopo)
        elif t == "Enquanto":
            self._expressao(cmd["filhos"][0], escopo)
            self._comandos(cmd["filhos"][1]["filhos"], escopo)
        elif t == "Retorno":
            tipo = self._expressao(cmd["filhos"][0], escopo) if cmd["filhos"] else "None"
            if escopo.tipo != "funcao":
                self._diagnostico("RETORNO_FORA_DE_FUNCAO", cmd,
                                  "'return' foi usado fora do corpo de uma função.",
                                  "Remova o 'return' ou coloque este trecho dentro de um 'def'.", escopo,
                                  lexema="return")
            else:
                escopo.retornos.append(tipo)
        else:
            self._expressao(cmd, escopo)

    def _atribuir(self, alvo, tipo, escopo):
        nome = alvo["valor"]
        s = escopo.simbolos[nome]
        if s.categoria == "funcao" and nome in escopo.definidos:
            self._diagnostico("REDEFINICAO_DE_FUNCAO", alvo,
                              f"'{nome}' era uma função (definida na linha {s.linha}) e agora recebe um valor; "
                              f"a função deixa de existir.",
                              f"Use outro nome para a variável, por exemplo '{nome}_valor'.", escopo)
            s.categoria = "variavel"
        if nome in EMBUTIDAS and nome not in escopo.definidos:
            self._diagnostico("NOME_EMBUTIDO_SOBRESCRITO", alvo,
                              f"a atribuição esconde a função embutida '{nome}'.",
                              f"Escolha outro nome, por exemplo '{nome}_valor'.", escopo)
        if nome not in escopo.definidos and s.sombreia is None:
            externo = escopo.busca_externa(nome)
            if externo is not None:
                s.sombreia = externo.escopo.nome
        s.tipos.append(tipo)
        s.atribuicoes.append({"linha": alvo["linha"], "coluna": alvo["coluna"], "tipo": tipo})
        escopo.definidos.add(nome)

    def _funcao(self, cmd, escopo):
        nome = cmd["valor"]
        s = escopo.simbolos[nome]
        pos = self._pos_nome(cmd)
        no_nome = {**cmd, "linha": pos["linha"], "coluna": pos["coluna"]}
        if nome in escopo.definidos:
            self._diagnostico("REDEFINICAO_DE_FUNCAO", no_nome,
                              f"'{nome}' já tinha sido definido na linha {s.linha}; esta definição substitui a "
                              f"anterior.", "Se as duas funções são diferentes, dê nomes diferentes a elas.", escopo)
            s.categoria = "funcao"
            s.parametros = [p["valor"] for p in cmd["filhos"][0]["filhos"]]
            s.linha, s.coluna, s.no = pos["linha"], pos["coluna"], cmd
        if nome in EMBUTIDAS:
            self._diagnostico("NOME_EMBUTIDO_SOBRESCRITO", no_nome,
                              f"a função definida esconde a função embutida '{nome}'.",
                              f"Escolha outro nome, por exemplo 'meu_{nome}'.", escopo)
        if nome not in escopo.definidos and s.sombreia is None:
            externo = escopo.busca_externa(nome)
            if externo is not None:
                s.sombreia = externo.escopo.nome
        escopo.definidos.add(nome)          # definida antes do corpo: permite recursão

        nome_escopo = nome if escopo.tipo == "global" else f"{escopo.nome}.{nome}"
        local = self._novo_escopo(nome_escopo, "funcao", escopo, cmd["linha"])
        params, corpo = cmd["filhos"]
        for p in params["filhos"]:
            if p["valor"] in local.simbolos:
                self._diagnostico("PARAMETRO_DUPLICADO", p,
                                  f"o parâmetro '{p['valor']}' aparece mais de uma vez na função '{nome}'.",
                                  "Renomeie um dos parâmetros.", local)
                continue
            ps = Simbolo(p["valor"], "parametro", local, p, p["linha"], p["coluna"])
            externo = local.busca_externa(p["valor"])
            ps.sombreia = externo.escopo.nome if externo else None
            ps.tipos.append(DESCONHECIDO)
            local.simbolos[p["valor"]] = ps
            local.definidos.add(p["valor"])
        self._coletar(corpo["filhos"], local)
        self._comandos(corpo["filhos"], local)

        retornos = local.retornos or ["None"]
        distintos = set(retornos)
        s.tipo_retorno = retornos[0] if len(distintos) == 1 else DESCONHECIDO

    # ------------------------------------------------------------ resolução de nomes
    def _resolver(self, no, escopo, chamada=False):
        """Retorna o Simbolo, o nome de uma embutida (str) ou None (já relatado)."""
        nome = no["valor"]
        if nome in escopo.simbolos:
            s = escopo.simbolos[nome]
            if nome in escopo.definidos:
                s.usos.append(_pos(no))
                return s
            if nome not in escopo.reportados:
                escopo.reportados.add(nome)
                self._relatar_antes(no, s, escopo, chamada)
            return None
        externo = escopo.busca_externa(nome)
        if externo is not None:
            # Dentro de uma função, o corpo só roda quando ela é chamada: nomes de escopos externos
            # são aceitos mesmo que recebam valor depois do 'def' (ver docs/semantica.md).
            externo.usos.append(_pos(no))
            return externo
        if nome in EMBUTIDAS:
            return nome
        if nome not in escopo.reportados:
            escopo.reportados.add(nome)
            dica = self._sugestao(nome, escopo)
            if chamada:
                self._diagnostico("FUNCAO_NAO_DEFINIDA", no,
                                  f"a função '{nome}' foi chamada, mas não foi definida neste escopo, em escopos "
                                  f"externos nem é uma função embutida.",
                                  (f"Defina a função com 'def {nome}(...):' antes de chamá-la." + dica).strip(), escopo)
            else:
                self._diagnostico("IDENTIFICADOR_NAO_DEFINIDO", no,
                                  f"o nome '{nome}' foi usado, mas não recebeu valor neste escopo nem em escopos "
                                  f"externos.",
                                  (f"Atribua um valor antes de usá-lo, por exemplo '{nome} = 0'." + dica).strip(),
                                  escopo)
        return None

    def _relatar_antes(self, no, s, escopo, chamada):
        nome = no["valor"]
        if s.categoria == "funcao":
            self._diagnostico("FUNCAO_USADA_ANTES_DA_DEFINICAO", no,
                              f"a função '{nome}' foi usada antes do seu 'def', que está na linha {s.linha}.",
                              f"Mova o 'def {nome}' para antes da linha {no['linha']}.", escopo)
        elif escopo.tipo == "funcao" and escopo.busca_externa(nome) is not None:
            externo = escopo.busca_externa(nome)
            self._diagnostico("LOCAL_USADA_ANTES_DA_ATRIBUICAO", no,
                              f"'{nome}' é local na função '{escopo.nome}' (recebe valor na linha {s.linha}), mas foi "
                              f"lido antes dessa atribuição. A variável '{nome}' do escopo {externo.escopo.nome} não é "
                              f"usada aqui.",
                              f"Atribua '{nome}' antes de lê-lo na função, ou use outro nome para a variável local.",
                              escopo)
        else:
            self._diagnostico("USO_ANTES_DA_ATRIBUICAO", no,
                              f"'{nome}' foi usado antes de receber valor; a primeira atribuição está na linha "
                              f"{s.linha}.",
                              f"Mova a atribuição de '{nome}' para antes da linha {no['linha']}.", escopo)

    # ------------------------------------------------------------ expressões
    def _expressao(self, no, escopo):
        t = no["tipo"]
        if t in _TIPO_LITERAL:
            return _TIPO_LITERAL[t]
        if t == "Identificador":
            alvo = self._resolver(no, escopo)
            if alvo is None:
                return DESCONHECIDO
            if isinstance(alvo, str):
                return FUNCAO
            return alvo.tipo_atual()
        if t == "Chamada":
            return self._chamada(no, escopo)
        if t == "OperacaoUnaria":
            tipo = self._expressao(no["filhos"][0], escopo)
            if tipo == DESCONHECIDO:
                return DESCONHECIDO
            if tipo not in NUMERICOS:
                self._diagnostico("TIPOS_INCOMPATIVEIS", no,
                                  f"o sinal '{no['valor']}' foi aplicado a um valor do tipo '{tipo}', mas só vale "
                                  f"para números.", "Use o sinal apenas com int ou float.", escopo,
                                  lexema=no["valor"])
                return DESCONHECIDO
            return "int" if tipo == "bool" else tipo
        if t == "OperacaoBinaria":
            return self._binaria(no, escopo)
        if t == "OperacaoRelacional":
            return self._relacional(no, escopo)
        return DESCONHECIDO

    def _chamada(self, no, escopo):
        nome = no["valor"]
        alvo = self._resolver(no, escopo, chamada=True)
        for arg in no["filhos"]:
            self._expressao(arg, escopo)
        n = len(no["filhos"])
        if alvo is None:
            return DESCONHECIDO
        if isinstance(alvo, str):
            minimo, maximo, retorno = EMBUTIDAS[alvo]
            if n < minimo or (maximo is not None and n > maximo):
                esperado = (f"{minimo}" if minimo == maximo else
                            f"de {minimo} a {maximo}" if maximo is not None else f"pelo menos {minimo}")
                self._diagnostico("NUMERO_DE_ARGUMENTOS", no,
                                  f"a função embutida '{nome}' recebe {esperado} argumento(s), mas foi chamada com {n}.",
                                  f"Ajuste a chamada de '{nome}' para {esperado} argumento(s).", escopo)
            return retorno
        if alvo.categoria != "funcao":
            tipo = alvo.tipo_atual()
            if tipo not in (DESCONHECIDO, FUNCAO):
                self._diagnostico("NAO_E_FUNCAO", no,
                                  f"'{nome}' é uma variável do tipo '{tipo}' (linha {alvo.linha}) e não pode ser "
                                  f"chamada como função.",
                                  f"Remova os parênteses ou use o nome de uma função.", escopo)
            return DESCONHECIDO
        esperado = len(alvo.parametros)
        if n != esperado:
            params = ", ".join(alvo.parametros) or "nenhum"
            self._diagnostico("NUMERO_DE_ARGUMENTOS", no,
                              f"a função '{nome}' (linha {alvo.linha}) tem {esperado} parâmetro(s) ({params}), mas "
                              f"foi chamada com {n} argumento(s).",
                              f"Passe exatamente {esperado} argumento(s) na chamada de '{nome}'.", escopo)
        return alvo.tipo_retorno or DESCONHECIDO

    def _binaria(self, no, escopo):
        esq_no, dir_no = no["filhos"]
        a = self._expressao(esq_no, escopo)
        b = self._expressao(dir_no, escopo)
        op = no["valor"]
        if op == "/" and dir_no["tipo"] in ("LiteralInteiro", "LiteralReal") and float(dir_no["valor"]) == 0:
            self._diagnostico("DIVISAO_POR_ZERO", no, "o divisor é o número zero.",
                              "Troque o divisor ou verifique antes se ele é diferente de zero.", escopo, lexema="/")
            return DESCONHECIDO
        if DESCONHECIDO in (a, b):
            return DESCONHECIDO
        num_a, num_b = a in NUMERICOS, b in NUMERICOS
        if num_a and num_b:
            if op == "/":
                return "float"
            return "float" if "float" in (a, b) else "int"
        if op == "+" and a == b == "str":
            return "str"
        if op == "*" and {a, b} <= {"str", "int", "bool"} and "str" in (a, b) and a != b:
            return "str"
        dicas = {
            "+": "Para juntar texto e número, converta o número com str(...); para somar, converta o texto com "
                 "int(...) ou float(...).",
            "*": "Um texto só pode ser repetido por um número inteiro (ex.: 'ab' * 3).",
        }
        self._diagnostico("TIPOS_INCOMPATIVEIS", no,
                          f"o operador '{op}' não pode ser aplicado a '{a}' e '{b}'.",
                          dicas.get(op, f"O operador '{op}' só vale para números (int ou float)."), escopo, lexema=op)
        return DESCONHECIDO

    def _relacional(self, no, escopo):
        a = self._expressao(no["filhos"][0], escopo)
        b = self._expressao(no["filhos"][1], escopo)
        op = no["valor"]
        if op in ("==", "!=") or DESCONHECIDO in (a, b):
            return "bool"
        if (a in NUMERICOS and b in NUMERICOS) or a == b == "str":
            return "bool"
        self._diagnostico("TIPOS_INCOMPATIVEIS", no,
                          f"o operador '{op}' não compara '{a}' com '{b}'.",
                          "Compare números com números ou textos com textos; converta um dos lados se preciso.",
                          escopo, lexema=op)
        return "bool"

    # ------------------------------------------------------------ resultado
    def _resultado(self):
        tabela, escopos = [], []
        for e in self.escopos:
            simbolos = sorted(e.simbolos.values(), key=lambda s: (s.linha, s.coluna))
            tabela += [s.para_dict() for s in simbolos]
            escopos.append({"nome": e.nome, "tipo": e.tipo, "linha": e.linha,
                            "pai": e.pai.nome if e.pai else None, "simbolos": [s.nome for s in simbolos]})
        diagnosticos = sorted(self.erros, key=lambda d: (d["linha"], d["coluna"]))
        erros = [d for d in diagnosticos if d["gravidade"] == "erro"]
        avisos = [d for d in diagnosticos if d["gravidade"] == "aviso"]
        return tabela, escopos, erros, avisos


def analisar_semantico(ast, tokens=None):
    """Retorna (tabela_de_simbolos, escopos, erros, avisos) a partir de uma AST válida.

    ``tokens`` (opcional) é a lista do scanner, usada só para localizar o nome das funções.
    """
    return AnalisadorSemantico(tokens).analisar(ast)
