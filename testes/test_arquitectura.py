"""Garante as regras de arquitectura da secção 5.3 do plano."""

import ast
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent / "ecocity"
INTERFACE = RAIZ / "interface"


def _importa_pygame(codigo: str) -> bool:
    for no in ast.walk(ast.parse(codigo)):
        if isinstance(no, ast.Import):
            nomes = [a.name for a in no.names]
        elif isinstance(no, ast.ImportFrom):
            nomes = [no.module or ""]
        else:
            continue
        if any(n.split(".")[0] == "pygame" for n in nomes):
            return True
    return False


def test_detector_reconhece_as_duas_formas_de_importar():
    assert _importa_pygame("import pygame.font")
    assert _importa_pygame("from pygame import Rect")
    assert not _importa_pygame("import math")


def test_so_a_interface_importa_pygame():
    culpados = [
        str(f.relative_to(RAIZ))
        for f in RAIZ.rglob("*.py")
        if INTERFACE not in f.parents and _importa_pygame(f.read_text(encoding="utf-8"))
    ]
    assert culpados == []
