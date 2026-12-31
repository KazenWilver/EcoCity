"""Os presidentes que comparam jogadas: Utilidade e Minimax."""

import gc
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import replace
from math import inf
from time import perf_counter

from ecocity.agentes.candidatas import gerar, imaginar, planear
from ecocity.agentes.registo import Agente, RegistoDecisao
from ecocity.agentes.sitios import Sitios
from ecocity.logica.conhecimento import Base
from ecocity.logica.conselheira import aconselhar
from ecocity.nucleo.accoes import Accao, aplicar_accao
from ecocity.nucleo.estado import Estado
from ecocity.nucleo.indicadores import ids
from ecocity.pesquisa.minimax import minimax

DERROTA = 1000.0  # mais do que qualquer diferença de IDS


def vantagem(estado: Estado, eu: int) -> float:
    """Diferença de IDS, mais o rio, menos a multa de quem deve dinheiro."""
    if estado.rio <= 0:
        return -DERROTA  # perdem os dois
    opcoes, ele = estado.regras["minimax"], 1 - eu
    total = ids(estado, eu) - ids(estado, ele) + opcoes["peso_rio"] * estado.rio
    limite = estado.regras["economia"]["turnos_falencia"]
    for jogador, sinal in ((eu, -1), (ele, 1)):
        cidade = estado.cidades[jogador]
        if cidade.turnos_negativos >= limite:
            total += sinal * DERROTA
        elif cidade.saldo < 0:
            total += sinal * opcoes["multa_saldo"]
    return total


@contextmanager
def _sem_limpezas() -> Iterator[None]:
    """Adia a limpeza da memória do Python, que a meio da pesquisa demora e não liberta nada."""
    ligada = gc.isenabled()
    gc.disable()
    try:
        yield
    finally:
        if ligada:
            gc.enable()


class JogoDeCidades:
    """Mostra o EcoCity ao Minimax, visto por quem joga em ``raiz``."""

    def __init__(self, raiz: Estado, primeiras: list[Accao], base: Base, valor=vantagem):
        self.raiz, self.primeiras, self.base = raiz, primeiras, base
        self.eu, self._valor = raiz.jogador, valor
        self._imaginados = [raiz]

    def jogadas(self, estado: Estado) -> list[Accao]:
        return self.primeiras if estado is self.raiz else imaginar(estado, self.base)

    def aplicar(self, estado: Estado, jogada: Accao) -> Estado:
        """O mesmo estado aparece em várias voltas da pesquisa: guarda-se."""
        chave = "depois de", jogada
        if chave not in estado.memo:
            estado.memo[chave] = aplicar_accao(estado, jogada)
            self._imaginados.append(estado.memo[chave])
        return estado.memo[chave]

    def esquecer(self) -> None:
        """Deita fora os futuros imaginados, sem esperar pela limpeza da memória."""
        for estado in self._imaginados:
            estado.memo.clear()

    def maximiza(self, estado: Estado) -> bool:
        return estado.jogador == self.eu

    def acabou(self, estado: Estado) -> bool:
        return estado.resultado is not None

    def valor(self, estado: Estado) -> float:
        return self._valor(estado, self.eu)


class Minimax(Agente):
    """A sequência completa: a lógica diz o quê, o CSP diz onde, o Minimax compara."""

    nome = "minimax"
    valor = staticmethod(vantagem)

    def __init__(self, base: Base, max_ms: float = inf):
        self.base, self.max_ms = base, max_ms

    def profundidade(self, estado: Estado) -> int:
        return estado.regras["minimax"]["profundidade"]

    def decidir(self, estado: Estado) -> RegistoDecisao:
        comeco, opcoes = perf_counter(), estado.regras["minimax"]
        parecer = aconselhar(estado, estado.jogador, self.base)
        sitios = Sitios(estado)
        plano = planear(estado, parecer, sitios)
        # Os futuros imaginados não partilham contas com a partida verdadeira.
        raiz = replace(estado, regras=estado.regras.estimadas, dias={})
        jogo = JogoDeCidades(raiz, gerar(estado, parecer, sitios, plano), self.base, self.valor)
        with _sem_limpezas():
            analise = minimax(
                jogo,
                raiz,
                self.profundidade(estado),
                cortes=opcoes["cortes_alfa_beta"],
                max_nos=opcoes["max_nos_minimax"],
                # A lógica e o CSP já gastaram parte do tempo.
                max_ms=self.max_ms - 1000 * (perf_counter() - comeco),
            )
            jogo.esquecer()
        tempo = 1000 * (perf_counter() - comeco)
        escolhida = analise.melhor.jogada
        return RegistoDecisao(self.nome, estado, escolhida, parecer, plano, analise, 0, tempo)


class Utilidade(Minimax):
    """As mesmas candidatas, mas só olha uma jogada à frente e só para a sua cidade."""

    nome = "utilidade"
    valor = staticmethod(ids)

    def profundidade(self, estado: Estado) -> int:
        return 1
