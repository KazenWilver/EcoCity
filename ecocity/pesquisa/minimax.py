"""Minimax com cortes alfa-beta para qualquer jogo de dois jogadores. Não conhece o EcoCity."""

from collections.abc import Sequence
from dataclasses import dataclass, field
from math import inf
from time import perf_counter
from typing import Any, Protocol


class Jogo(Protocol):
    """O que a pesquisa precisa de saber de um jogo."""

    def jogadas(self, estado: Any) -> Sequence:
        """As jogadas a considerar. As mais prometedoras primeiro: assim corta-se mais."""

    def aplicar(self, estado: Any, jogada: Any) -> Any: ...

    def maximiza(self, estado: Any) -> bool:
        """Se é a vez de quem quer o valor mais alto."""

    def acabou(self, estado: Any) -> bool: ...

    def valor(self, estado: Any) -> float:
        """Quanto vale este estado para quem maximiza."""


@dataclass(frozen=True)
class Avaliada:
    """Uma jogada da raiz e o pior que lhe pode acontecer."""

    jogada: Any
    valor: float
    exacto: bool  # se não, um corte provou que vale isto ou menos
    resposta: Any  # a melhor resposta do adversário que se encontrou


@dataclass(frozen=True)
class Analise:
    """O que a pesquisa concluiu e o trabalho que teve."""

    avaliadas: tuple[Avaliada, ...]  # da melhor para a pior; a primeira é a melhor
    profundidade: int  # a última que se completou
    nos: int  # estados visitados, com os das profundidades menores
    cortados: int  # ramos que nem se abriram
    tempo_ms: float = field(compare=False)

    @property
    def melhor(self) -> Avaliada:
        return self.avaliadas[0]


class _SemTempo(Exception):
    """Chegou-se ao limite de nós ou ao prazo."""


class _Procura:
    def __init__(self, jogo: Jogo, cortes: bool, max_nos: float):
        self.jogo, self.cortes, self.max_nos = jogo, cortes, max_nos
        self.nos = self.cortados = 0
        self.prazo = inf  # a primeira volta acaba sempre, para haver uma resposta

    def _filho(self, estado: Any, jogada: Any) -> Any:
        if self.nos >= self.max_nos or perf_counter() > self.prazo:
            raise _SemTempo
        self.nos += 1
        return self.jogo.aplicar(estado, jogada)

    def _valor(self, estado: Any, falta: int, alfa: float, beta: float) -> tuple[float, Any]:
        """Valor do estado e a jogada que lá leva.

        ``alfa`` é o que quem maximiza já tem garantido noutro ramo; ``beta``, o mesmo
        para quem minimiza. Quando ``alfa >= beta``, um dos dois nunca deixa chegar aqui.
        """
        jogo = self.jogo
        jogadas = () if falta == 0 or jogo.acabou(estado) else jogo.jogadas(estado)
        if not jogadas:
            return jogo.valor(estado), None
        maximiza = jogo.maximiza(estado)
        melhor, escolhida = -inf if maximiza else inf, None
        for i, jogada in enumerate(jogadas):
            valor, _ = self._valor(self._filho(estado, jogada), falta - 1, alfa, beta)
            if escolhida is None or (valor > melhor if maximiza else valor < melhor):
                melhor, escolhida = valor, jogada
            if maximiza:
                alfa = max(alfa, melhor)
            else:
                beta = min(beta, melhor)
            if self.cortes and alfa >= beta:
                self.cortados += len(jogadas) - i - 1
                break
        return melhor, escolhida

    def raiz(
        self, estado: Any, jogadas: Sequence, profundidade: int, folga: float
    ) -> list[Avaliada]:
        avaliadas, alfa = [], -inf
        for jogada in jogadas:
            filho = self._filho(estado, jogada)
            limite = alfa - folga  # abaixo disto, a jogada já não interessa
            valor, resposta = self._valor(filho, profundidade - 1, limite, inf)
            # A uma jogada de distância não há nada para cortar: o valor é sempre exacto.
            exacto = valor > limite or not self.cortes or profundidade == 1
            avaliadas.append(Avaliada(jogada, valor, exacto, resposta))
            alfa = max(alfa, valor)
        # Com o mesmo valor, primeiro as exactas: só essas podem ser a escolhida.
        return sorted(avaliadas, key=lambda a: (-a.valor, not a.exacto))


def minimax(
    jogo: Jogo,
    estado: Any,
    profundidade: int,
    *,
    cortes: bool = True,
    max_nos: float = inf,
    max_ms: float = inf,
    folga: float = 0,
) -> Analise:
    """A melhor jogada para quem joga em ``estado``, que tem de ser quem maximiza.

    Procura a 1 jogada, depois a 2, até ``profundidade``. Cada volta ordena a seguinte.
    Se os nós ou o tempo acabarem a meio de uma volta, fica a resposta da anterior.
    Só com ``max_ms`` é que a resposta depende da rapidez do computador.
    ``folga`` dá também o valor exacto das jogadas que perdem menos do que isso.
    """
    comeco = perf_counter()
    procura = _Procura(jogo, cortes, max_nos)
    jogadas = jogo.jogadas(estado)
    avaliadas, completa = [], 0
    for nivel in range(1, profundidade + 1):
        try:
            avaliadas = procura.raiz(estado, jogadas, nivel, folga)
        except _SemTempo:
            break
        completa = nivel
        procura.prazo = comeco + max_ms / 1000
        jogadas = [a.jogada for a in avaliadas]
    if not avaliadas:
        raise ValueError("Sem jogadas, ou sem nós para comparar uma vez cada jogada")
    tempo = 1000 * (perf_counter() - comeco)
    return Analise(tuple(avaliadas), completa, procura.nos, procura.cortados, tempo)
