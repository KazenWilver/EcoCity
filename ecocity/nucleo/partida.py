"""Joga uma partida completa, sem gráficos."""

from collections.abc import Iterator
from typing import Protocol

from ecocity.nucleo.accoes import Accao, aplicar_accao
from ecocity.nucleo.estado import Estado, estado_inicial
from ecocity.nucleo.regras import Regras


class Presidente(Protocol):
    """Quem decide por uma cidade: pessoa, agente aleatório ou IA."""

    def escolher(self, estado: Estado) -> Accao: ...


def jogar(regras: Regras, presidentes: tuple[Presidente, Presidente]) -> Iterator[Estado]:
    """Produz o estado inicial e o estado depois de cada acção, até ao fim."""
    estado = estado_inicial(regras)
    yield estado
    while estado.resultado is None:
        accao = presidentes[estado.jogador].escolher(estado)
        estado = aplicar_accao(estado, accao)
        yield estado
