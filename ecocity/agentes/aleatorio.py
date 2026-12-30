"""Presidente que joga ao acaso. Serve de referência para comparar os outros."""

import random

from ecocity.nucleo.accoes import Accao, accoes_legais
from ecocity.nucleo.estado import Estado


class Aleatorio:
    """Sorteia entre todas as acções legais, com uma semente própria."""

    def __init__(self, semente: int | str):
        self._sorteio = random.Random(semente)

    def escolher(self, estado: Estado) -> Accao:
        return self._sorteio.choice(accoes_legais(estado))
