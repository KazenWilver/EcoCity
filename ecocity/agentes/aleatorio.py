"""Presidente que joga ao acaso. Serve de referência para comparar os outros."""

import random

from ecocity.agentes.registo import Agente, RegistoDecisao
from ecocity.nucleo.accoes import accoes_legais
from ecocity.nucleo.estado import Estado


class Aleatorio(Agente):
    """Sorteia entre todas as acções legais, com uma semente própria."""

    def __init__(self, semente: int | str):
        self._sorteio = random.Random(semente)

    def decidir(self, estado: Estado) -> RegistoDecisao:
        legais = accoes_legais(estado)
        return RegistoDecisao(
            "aleatorio", estado, self._sorteio.choice(legais), sorteadas=len(legais)
        )
