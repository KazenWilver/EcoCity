"""Garante as regras de arquitectura da secção 5.3 do plano."""

import ast
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent / "ecocity"
INTERFACE = RAIZ / "interface"


def _importa(codigo: str, *pacotes: str) -> bool:
    for no in ast.walk(ast.parse(codigo)):
        if isinstance(no, ast.Import):
            nomes = [a.name for a in no.names]
        elif isinstance(no, ast.ImportFrom):
            nomes = [no.module or ""]
        else:
            continue
        if any(n.split(".")[0] in pacotes for n in nomes):
            return True
    return False


def test_detector_reconhece_as_duas_formas_de_importar():
    assert _importa("import pygame.font", "pygame")
    assert _importa("from pygame import Rect", "pygame")
    assert not _importa("import math", "pygame")


def test_so_a_interface_importa_pygame():
    culpados = [
        str(f.relative_to(RAIZ))
        for f in RAIZ.rglob("*.py")
        if INTERFACE not in f.parents and _importa(f.read_text(encoding="utf-8"), "pygame")
    ]
    assert culpados == []


def test_so_o_treino_precisa_do_gymnasium():
    culpados = [
        f.name for f in RAIZ.rglob("*.py") if _importa(f.read_text(encoding="utf-8"), "gymnasium")
    ]
    assert culpados == ["ambiente.py"]


def test_so_o_treino_precisa_do_scikit_learn():
    """O jogo corre sem as bibliotecas de treino, e o executável fica mais leve."""
    culpados = [
        f.name
        for f in RAIZ.rglob("*.py")
        if _importa(f.read_text(encoding="utf-8"), "sklearn", "numpy", "pandas")
    ]
    assert culpados == ["treino.py"]
