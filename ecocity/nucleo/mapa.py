"""Grelha do jogo e zonas. As casas são pares ``(coluna, linha)`` a contar de 0."""

from dataclasses import dataclass
from enum import Enum
from functools import lru_cache

Casa = tuple[int, int]


class Zona(Enum):
    DISTRITO_1 = "distrito 1"
    DISTRITO_2 = "distrito 2"
    MARGEM = "margem"
    RIO = "rio"


def distancia(a: Casa, b: Casa) -> int:
    """Distância de Manhattan: passos na horizontal mais passos na vertical."""
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


@dataclass(frozen=True)
class Mapa:
    colunas: int
    linhas: int
    colunas_distrito: int
    colunas_margem: int
    colunas_rio: int
    linha_ponte: int
    avenida: int

    def contem(self, casa: Casa) -> bool:
        return 0 <= casa[0] < self.colunas and 0 <= casa[1] < self.linhas

    def zona(self, casa: Casa) -> Zona:
        # A distância à borda mais próxima trata os dois lados como um espelho.
        da_borda = min(casa[0], self.colunas - 1 - casa[0])
        if da_borda < self.colunas_distrito:
            return Zona.DISTRITO_1 if casa[0] < self.colunas // 2 else Zona.DISTRITO_2
        if da_borda < self.colunas_distrito + self.colunas_margem:
            return Zona.MARGEM
        return Zona.RIO

    def pode_construir(self, jogador: int, casa: Casa) -> bool:
        """O jogador (0 ou 1) constrói no seu distrito e nas duas margens."""
        proprio = Zona.DISTRITO_1 if jogador == 0 else Zona.DISTRITO_2
        return self.contem(casa) and self.zona(casa) in (proprio, Zona.MARGEM)

    @lru_cache(maxsize=16)  # noqa: B019  (um mapa por jogo; não muda)
    def terreno_de(self, jogador: int) -> frozenset[Casa]:
        """Todas as casas onde o jogador pode construir."""
        casas = ((x, y) for x in range(self.colunas) for y in range(self.linhas))
        return frozenset(c for c in casas if self.pode_construir(jogador, c))

    def vizinhas(self, casa: Casa) -> list[Casa]:
        """Casas ao lado. A primeira é a do lado do rio, para o mapa ser um espelho."""
        x, y = casa
        rio = 1 if x < self.colunas // 2 else -1
        lados = [(x + rio, y), (x - rio, y), (x, y - 1), (x, y + 1)]
        return [c for c in lados if self.contem(c)]

    def espelho(self, casa: Casa) -> Casa:
        return self.colunas - 1 - casa[0], casa[1]

    def entrada_da_ponte(self, jogador: int) -> Casa:
        """A casa da margem do jogador onde a ponte começa."""
        esquerda = (self.colunas_distrito + self.colunas_margem - 1, self.linha_ponte)
        return esquerda if jogador == 0 else self.espelho(esquerda)

    def ordem(self, casa: Casa) -> tuple[int, int, int]:
        """Chave de desempate igual para os dois lados do rio."""
        return casa[1], min(casa[0], self.colunas - 1 - casa[0]), casa[0]

    def ruas_iniciais(self) -> frozenset[Casa]:
        """A ponte, as margens ao lado dela e uma avenida em cada distrito."""
        inicio = self.colunas_distrito - self.avenida
        return frozenset((x, self.linha_ponte) for x in range(inicio, self.colunas - inicio))
