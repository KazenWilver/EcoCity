"""Presidente reactivo: percebe, aplica as regras e age. Não compara nem prevê."""

from time import perf_counter

from ecocity.agentes.registo import Agente, RegistoDecisao
from ecocity.agentes.sitios import Sitios
from ecocity.logica.conhecimento import MELHORA, Base
from ecocity.logica.conselheiro import Parecer, aconselhar
from ecocity.nucleo.accoes import Accao, Construir, Melhorar, Poupar
from ecocity.nucleo.estado import Estado


class Reactivo(Agente):
    """Faz o primeiro conselho da lógica que consegue pagar, na melhor casa."""

    def __init__(self, base: Base):
        self.base = base

    def decidir(self, estado: Estado) -> RegistoDecisao:
        comeco = perf_counter()
        parecer = aconselhar(estado, estado.jogador, self.base)
        accao = self._reagir(estado, parecer)
        tempo = 1000 * (perf_counter() - comeco)
        return RegistoDecisao("reactivo", estado, accao, parecer, tempo_ms=tempo)

    def _reagir(self, estado: Estado, parecer: Parecer) -> Accao:
        sitios = Sitios(estado)
        for conselho in parecer.a_seguir:
            if conselho.grau == MELHORA:
                if casas := sitios.por_melhorar(conselho.tipo):
                    return Melhorar(casas[0])
            elif casas := sitios.melhores(conselho.tipo):
                return Construir(conselho.tipo, casas[0])
        return Poupar()
