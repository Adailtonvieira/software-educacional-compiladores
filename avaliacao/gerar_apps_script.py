"""Gera criar_formulario.gs a partir de instrumento.json (fonte única das perguntas).

Uso: python avaliacao/gerar_apps_script.py
"""

import json
import os

AQUI = os.path.dirname(os.path.abspath(__file__))


def gerar():
    with open(os.path.join(AQUI, "instrumento.json"), encoding="utf-8") as f:
        inst = json.load(f)
    with open(os.path.join(AQUI, "criar_formulario.gs.template"), encoding="utf-8") as f:
        modelo = f.read()
    return modelo.replace("__INSTRUMENTO__", json.dumps(inst, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    destino = os.path.join(AQUI, "criar_formulario.gs")
    with open(destino, "w", encoding="utf-8") as f:
        f.write(gerar())
    print(f"Gerado {destino}")
