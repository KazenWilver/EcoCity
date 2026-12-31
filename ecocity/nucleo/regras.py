"""Regras do jogo, lidas de ``config/jogo.toml``, e a pesquisa de ``config/ia.toml``."""

from dataclasses import dataclass
from functools import cached_property
from math import inf

from ecocity.configuracao import ErroConfiguracao, carregar
from ecocity.nucleo.mapa import Mapa
from ecocity.pesquisa.caminhos import PRIORIDADES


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


def _validar_pesquisa(pesquisa: dict) -> None:
    """Um engano em ``ia.toml`` tem de se perceber logo, porque se altera ao vivo."""
    algoritmo, peso = pesquisa.get("algoritmo"), pesquisa.get("peso_heuristica")
    if algoritmo not in PRIORIDADES:
        opcoes = ", ".join(PRIORIDADES)
        raise ErroConfiguracao(f"ia.toml: algoritmo {algoritmo!r} não existe. Usa: {opcoes}")
    if not isinstance(peso, int | float) or not 0 <= peso < inf:
        raise ErroConfiguracao(f"ia.toml: peso_heuristica tem de ser 0 ou mais, não {peso!r}")


def carregar_regras() -> Regras:
    pesquisa = carregar("ia").get("pesquisa", {})
    _validar_pesquisa(pesquisa)
    regras = Regras(carregar("jogo") | {"pesquisa": pesquisa})
    try:
        _ = regras.mapa, regras.edificios
        custos = regras["ligacao"]["rua"], regras["ligacao"]["casa_nova"]
    except (KeyError, TypeError) as erro:
        raise ErroConfiguracao(f"jogo.toml está incompleto: {erro}") from erro
    if min(custos) <= 0:
        raise ErroConfiguracao("jogo.toml: os custos de [ligacao] têm de ser maiores que 0")
    return regras
