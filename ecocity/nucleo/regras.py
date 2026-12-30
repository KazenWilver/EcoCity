"""Regras do jogo, lidas de ``config/jogo.toml``."""

from dataclasses import dataclass
from functools import cached_property

from ecocity.configuracao import ErroConfiguracao, carregar
from ecocity.nucleo.mapa import Mapa


@dataclass(frozen=True)
class TipoEdificio:
    """Uma linha do catálogo. Energia e água: positivo produz, negativo consome."""

    id: str
    nome: str
    custo: int
    manutencao: int
    energia: int
    agua: int
    moradores: int
    empregos: int
    poluicao: int

    @property
    def renovavel(self) -> bool:
        """Produz energia sem poluir."""
        return self.energia > 0 and self.poluicao <= 0


@dataclass(frozen=True)
class Regras:
    """Todos os números do jogo. Cada secção do ficheiro é um dicionário."""

    dados: dict

    @cached_property
    def mapa(self) -> Mapa:
        return Mapa(**self.dados["mapa"])

    @cached_property
    def edificios(self) -> dict[str, TipoEdificio]:
        return {i: TipoEdificio(id=i, **d) for i, d in self.dados["edificios"].items()}

    @property
    def turnos(self) -> int:
        return self.dados["partida"]["turnos"]

    def __getitem__(self, seccao: str) -> dict:
        return self.dados[seccao]


def carregar_regras() -> Regras:
    regras = Regras(carregar("jogo"))
    try:
        _ = regras.mapa, regras.edificios
    except (KeyError, TypeError) as erro:
        raise ErroConfiguracao(f"jogo.toml está incompleto: {erro}") from erro
    return regras
