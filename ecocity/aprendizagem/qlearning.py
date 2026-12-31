"""Q-learning com uma tabela. Não conhece o jogo: aprende qualquer mundo com estados e acções.

O mundo tem a interface do Gymnasium: ``reset`` dá o primeiro estado e ``step`` faz uma acção.
Se nem todas as acções servirem num estado, o mundo diz quais em ``info[POSSIVEIS]``.
"""

from collections.abc import Callable, Iterable, Iterator, Sequence
from dataclasses import dataclass
from random import Random

POSSIVEIS = "possiveis"


@dataclass(frozen=True)
class Passo:
    """O que aconteceu depois de uma acção."""

    estado: int
    accao: int
    recompensa: float
    seguinte: int
    acabou: bool
    possiveis: Sequence[int] | None = None  # as acções no estado seguinte; ``None`` são todas


class Tabela:
    """Uma nota para cada par "estado e acção", e quantas vezes cada um foi experimentado."""

    def __init__(self, accoes: int):
        self.accoes = accoes
        self._notas: dict[int, list[float]] = {}  # só os estados por onde já passou
        self._visitas: dict[int, list[int]] = {}

    @property
    def estados(self) -> list[int]:
        return sorted(self._notas)

    def notas(self, estado: int) -> Sequence[float]:
        return self._notas.get(estado, [0.0] * self.accoes)

    def visitas(self, estado: int) -> Sequence[int]:
        return self._visitas.get(estado, [0] * self.accoes)

    def repor(self, estado: int, notas: list[float], visitas: list[int]) -> None:
        """Volta a pôr uma linha que estava guardada."""
        self._notas[estado], self._visitas[estado] = notas, visitas

    def escolher(
        self,
        estado: int,
        acaso: Random,
        epsilon: float = 0.0,
        possiveis: Sequence[int] | None = None,
    ) -> int:
        """Com probabilidade ``epsilon`` explora. Senão, a melhor nota; se empatar, sorteia."""
        possiveis = possiveis or range(self.accoes)
        if epsilon and acaso.random() < epsilon:
            return acaso.choice(possiveis)
        notas = self.notas(estado)
        melhor = max(notas[a] for a in possiveis)
        return acaso.choice([a for a in possiveis if notas[a] == melhor])

    def aprender(self, passo: Passo, alfa: float, gama: float) -> None:
        """nota ← nota + α · (recompensa + γ · melhor nota seguinte − nota)

        As primeiras experiências de um par pesam mais: α começa em 1 e desce até ``alfa``.
        """
        seguintes = self.notas(passo.seguinte)
        possiveis = passo.possiveis or range(self.accoes)
        futuro = 0.0 if passo.acabou else max(seguintes[a] for a in possiveis)
        notas = self._notas.setdefault(passo.estado, [0.0] * self.accoes)
        visitas = self._visitas.setdefault(passo.estado, [0] * self.accoes)
        visitas[passo.accao] += 1
        alfa = max(alfa, 1 / visitas[passo.accao])
        notas[passo.accao] += alfa * (passo.recompensa + gama * futuro - notas[passo.accao])

    def estudar(self, episodio: Iterable[Passo], alfa: float, gama: float) -> None:
        """Do fim para o princípio: o que se ganhou no fim chega ao começo de uma só vez."""
        for passo in reversed(list(episodio)):
            self.aprender(passo, alfa, gama)


def viver(
    mundo, tabela: Tabela, acaso: Random, epsilon: float, semente: int, opcoes: dict | None = None
) -> list[Passo]:
    """Um episódio inteiro, sem mudar a tabela. As ``opcoes`` são para o ``reset`` do mundo."""
    estado, info = mundo.reset(seed=semente, options=opcoes)
    passos, acabou, interrompido = [], False, False
    while not (acabou or interrompido):
        accao = tabela.escolher(estado, acaso, epsilon, info.get(POSSIVEIS))
        seguinte, recompensa, acabou, interrompido, info = mundo.step(accao)
        passos.append(Passo(estado, accao, recompensa, seguinte, acabou, info.get(POSSIVEIS)))
        estado = seguinte
    return passos


def exploracao(feitos: int, total: int, inicio: float, fim: float) -> float:
    """ε desce em linha recta até meio do treino e depois fica no mínimo."""
    return max(fim, inicio - (inicio - fim) * 2 * feitos / total)


def treinar(
    tabela: Tabela,
    jogar: Callable[[Tabela, float, range], Iterable[list[Passo]]],
    *,
    partidas: int,
    ronda: int,
    epsilon: tuple[float, float],
    alfa: float,
    gama: float,
) -> Iterator[int]:
    """Muda a tabela, ronda a ronda, e diz quantas partidas já fez.

    ``jogar`` recebe a tabela, ε e os números das partidas, e devolve os episódios por ordem.
    """
    for primeira in range(0, partidas, ronda):
        numeros = range(primeira, min(primeira + ronda, partidas))
        for episodio in jogar(tabela, exploracao(primeira, partidas, *epsilon), numeros):
            tabela.estudar(episodio, alfa, gama)
        yield numeros.stop
