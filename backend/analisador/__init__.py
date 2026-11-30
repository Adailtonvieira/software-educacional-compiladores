"""Pacote do analisador educacional: scanner (Etapa 3), parser (Etapa 4) e análise semântica (Etapa 5)."""

from .lexico import analisar_lexico, gerar_tokens_estruturais
from .sintatico import analisar_sintatico, GRAMATICA, SIMBOLO_INICIAL
from .semantico import analisar_semantico, REGRAS, EMBUTIDAS

__all__ = ["analisar_lexico", "gerar_tokens_estruturais", "analisar_sintatico", "GRAMATICA", "SIMBOLO_INICIAL",
           "analisar_semantico", "REGRAS", "EMBUTIDAS"]
