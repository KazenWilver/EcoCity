"""Os presidentes que comparam jogadas: Utilidade e Minimax."""

import gc
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import replace
from math import inf
from random import Random
from time import perf_counter

from ecocity.agentes.candidatas import gerar, imaginar, planear
from ecocity.agentes.registo import Agente, RegistoDecisao
from ecocity.agentes.sitios import Sitios
from ecocity.aprendizagem.desafio import Nivel
from ecocity.aprendizagem.historico import Historico
from ecocity.aprendizagem.modelo import EstiloPrevisto, Modelo
from ecocity.logica.conhecimento import Base
from ecocity.logica.conselheira import aconselhar
from ecocity.nucleo.accoes import Accao, aplicar_accao
from ecocity.nucleo.estado import Estado
from ecocity.nucleo.indicadores import ids
from ecocity.pesquisa.minimax import Analise, Avaliada, minimax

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

    def __init__(
        self, raiz: Estado, primeiras: list[Accao], base: Base, valor=vantagem, esperados=()
    ):
        self.esperados = esperados  # os edifícios preferidos do adversário
        self.raiz, self.primeiras, self.base = raiz, primeiras, base
        self.eu, self._valor = raiz.jogador, valor
        self._imaginados = [raiz]

    def jogadas(self, estado: Estado) -> list[Accao]:
        if estado is self.raiz:
            return self.primeiras
        return imaginar(estado, self.base, () if self.maximiza(estado) else self.esperados)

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

    def __init__(self, base: Base, max_ms: float = inf, modelo: Modelo | None = None, semente=0):
        self.base, self.max_ms, self.modelo = base, max_ms, modelo
        self._acaso = Random(semente)  # só serve com folga
        self.nivel: Nivel | None = None  # muda-o quem ajusta o desafio
        self._historicos = [Historico(j, base) for j in (0, 1)] if modelo else []

    def profundidade(self, estado: Estado) -> int:
        return self.nivel.profundidade if self.nivel else estado.regras["minimax"]["profundidade"]

    @property
    def folga(self) -> float:
        return self.nivel.folga if self.nivel else 0

    def observar(self, antes: Estado, accao: Accao, depois: Estado) -> None:
        for historico in self._historicos:
            historico.observar(antes, accao, depois)

    def _reconhecer(self, estado: Estado) -> tuple[EstiloPrevisto | None, list[str]]:
        """O estilo do adversário e, se houver confiança, os edifícios que ele prefere.

        O Equilibrado não prefere nenhum: reconhecê-lo não muda a pesquisa.
        """
        previsto = None
        if self.modelo:
            previsto = self.modelo.prever(self._historicos[1 - estado.jogador])
        if previsto is None or previsto.confianca < estado.regras["estilo"]["confianca"]:
            return previsto, []
        return previsto, estado.regras["estilos"][previsto.estilo]["favoritos"]

    def _escolher(self, analise: Analise) -> Avaliada:
        """A melhor jogada ou, com folga, uma sorteada entre as que ficam perto dela."""
        if not self.folga:
            return analise.melhor
        minimo = analise.melhor.valor - self.folga
        # Depois de um corte só se sabe o máximo que a jogada vale: essas não contam.
        return self._acaso.choice([a for a in analise.avaliadas if a.exacto and a.valor >= minimo])

    def decidir(self, estado: Estado) -> RegistoDecisao:
        comeco, opcoes = perf_counter(), estado.regras["minimax"]
        previsto, esperados = self._reconhecer(estado)
        parecer = aconselhar(estado, estado.jogador, self.base)
        sitios = Sitios(estado)
        plano = planear(estado, parecer, sitios)
        # Os futuros imaginados não partilham contas com a partida verdadeira.
        raiz = replace(estado, regras=estado.regras.estimadas, dias={})
        primeiras = gerar(estado, parecer, sitios, plano)
        jogo = JogoDeCidades(raiz, primeiras, self.base, self.valor, esperados)
        with _sem_limpezas():
            analise = minimax(
                jogo,
                raiz,
                self.profundidade(estado),
                cortes=opcoes["cortes_alfa_beta"],
                max_nos=opcoes["max_nos_minimax"],
                # A lógica e o CSP já gastaram parte do tempo.
                max_ms=self.max_ms - 1000 * (perf_counter() - comeco),
                folga=self.folga,
            )
            jogo.esquecer()
        tempo = 1000 * (perf_counter() - comeco)
        return RegistoDecisao(
            self.nome,
            estado,
            self._escolher(analise).jogada,
            parecer,
            plano,
            analise,
            estilo=previsto,
            estilo_usado=bool(esperados),
            nivel=self.nivel,
            tempo_ms=tempo,
        )


class Utilidade(Minimax):
    """As mesmas candidatas, mas só olha uma jogada à frente e só para a sua cidade."""

    nome = "utilidade"
    valor = staticmethod(ids)

    def profundidade(self, estado: Estado) -> int:
        return 1
