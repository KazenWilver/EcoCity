"""Ligação dos edifícios à estrada. Versão provisória com BFS; a Parte 3 usa A*."""

from collections import deque

from ecocity.nucleo.estado import Estado
from ecocity.nucleo.mapa import Casa


def explorar(estado: Estado, jogador: int) -> dict[Casa, Casa]:
    """Parte de todas as estradas e espalha-se pelas casas livres do jogador.

    Devolve, para cada casa alcançada, a casa anterior no caminho mais curto.
    """
    mapa = estado.regras.mapa
    fila = deque(sorted(estado.estradas, key=mapa.ordem))
    anterior: dict[Casa, Casa] = {}
    while fila:
        actual = fila.popleft()
        for casa in mapa.vizinhas(actual):
            if casa in anterior or not estado.livre(casa):
                continue
            if mapa.pode_construir(jogador, casa):
                anterior[casa] = actual
                fila.append(casa)
    return anterior


def estrada_nova(estado: Estado, anterior: dict[Casa, Casa], casa: Casa) -> list[Casa] | None:
    """Casas de estrada a construir para ligar ``casa``; ``None`` se não houver caminho."""
    if casa not in anterior:
        return None
    caminho = []
    passo = anterior[casa]
    while passo not in estado.estradas:
        caminho.append(passo)
        passo = anterior[passo]
    return caminho
