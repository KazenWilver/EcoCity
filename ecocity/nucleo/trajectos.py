"""Caminho de um cidadão pelas ruas. Traduz a cidade para um problema de pesquisa."""

from dataclasses import dataclass
from functools import lru_cache
from typing import NamedTuple

from ecocity.nucleo.estado import Estado
from ecocity.nucleo.mapa import Casa, Mapa, distancia
from ecocity.pesquisa.caminhos import procurar

ESTIMATIVA = "estimativa"  # não procura: supõe uma rua a direito até ao destino


class Trajecto(NamedTuple):
    caminho: tuple[Casa, ...]  # da habitação ao destino
    custo: float


@lru_cache(maxsize=20_000)
def _ha_paragem(casa: Casa, paragens: frozenset[tuple[Casa, int]]) -> bool:
    return any(distancia(casa, p) <= alcance for p, alcance in paragens)


@dataclass(frozen=True)
class Rede:
    """Tudo o que decide um trajecto: ruas, paragens, custos e algoritmo.

    Duas redes iguais dão os mesmos caminhos. Por isso, um caminho já calculado
    serve para todos os estados que tenham a mesma rede.
    """

    mapa: Mapa
    ruas: frozenset[Casa]
    paragens: frozenset[tuple[Casa, int]]  # cada uma com o seu alcance
    custo_rua: float
    custo_servida: float
    algoritmo: str
    peso: float

    def custo(self, casa: Casa) -> float:
        servida = _ha_paragem(casa, self.paragens)
        return self.custo_servida if servida else self.custo_rua

    @property
    def passo_minimo(self) -> float:
        """O passo mais barato que existe. Mantém a heurística admissível."""
        return min(self.custo_rua, self.custo_servida) if self.paragens else self.custo_rua

    def trajecto(self, origem: Casa, destino: Casa) -> Trajecto | None:
        """Caminho da porta de casa à porta do destino, ou ``None`` se não houver."""
        if self.algoritmo == ESTIMATIVA:
            passo = (self.custo(origem) + self.custo(destino)) / 2
            return Trajecto((origem, destino), passo * distancia(origem, destino))
        return self._procurar(origem, destino)

    @lru_cache(maxsize=20_000)  # noqa: B019  (guarda redes pequenas, de propósito)
    def _procurar(self, origem: Casa, destino: Casa) -> Trajecto | None:
        minimo = self.passo_minimo

        def vizinhos(casa: Casa) -> list[tuple[Casa, float]]:
            passaveis = (v for v in self.mapa.vizinhas(casa) if v in self.ruas or v == destino)
            return [(v, self.custo(v)) for v in passaveis]

        pesquisa = procurar(
            origem,
            lambda casa: casa == destino,
            vizinhos,
            self.algoritmo,
            lambda casa: minimo * distancia(casa, destino),
            self.peso,
        )
        if pesquisa.caminho is None:
            return None
        return Trajecto(pesquisa.caminho, pesquisa.custo)


def rede_de(estado: Estado, jogador: int) -> Rede:
    """As ruas são de todos; as paragens que contam são as da própria cidade."""
    regras = estado.regras
    alcance = regras["distancias"]["paragem"]
    algoritmo = ESTIMATIVA if regras.estimar_trajectos else regras["pesquisa"]["algoritmo"]
    return Rede(
        mapa=regras.mapa,
        ruas=estado.estradas,
        paragens=frozenset(
            (casa, alcance + estado.dados(casa).alcance)
            for casa, tipo in estado.do_jogador(jogador)
            if tipo == "paragem"
        ),
        custo_rua=regras["trajectos"]["rua"],
        custo_servida=regras["trajectos"]["rua_servida"],
        algoritmo=algoritmo,
        peso=regras["pesquisa"]["peso_heuristica"],
    )
