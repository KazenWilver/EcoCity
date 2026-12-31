"""A cidade que se vê atrás do ecrã inicial."""

from ecocity.interface import (
    mapa,
)
from ecocity.interface.passeio import Passeio
from ecocity.interface.sessao import Sessao
from ecocity.interface.vida import Vida
from ecocity.nucleo.regras import carregar_regras


class Montra:
    """A cidade que se vê atrás do ecrã inicial: dois agentes rápidos a jogar sozinhos."""

    def __init__(self, sessao: Sessao, ms_por_custo: float):
        self.sessao = sessao
        self.passeio = Passeio(sessao, ms_por_custo)
        self.vida = Vida()

    def passar_tempo(self, ms: int) -> None:
        if self.sessao.acabou:
            self.sessao.recomecar()
            self.passeio.limpar()
            self.vida.limpar()
        self.sessao.passar_tempo(ms)
        self.sessao.sons.clear()
        self.passeio.passar_tempo(ms)
        estado = self.sessao.estado
        self.vida.passar_tempo(estado, ms, mapa.imagens(estado))


def criar_montra(semente: int, ms_por_custo: float) -> Montra:
    sessao = Sessao(carregar_regras(), semente, 0)
    sessao.demonstrar(("reactivo", "qlearning"), semente)
    return Montra(sessao, ms_por_custo)
