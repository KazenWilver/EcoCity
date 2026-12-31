"""Regras do jogo, lidas de ``config/jogo.toml``, e a pesquisa de ``config/ia.toml``."""

from dataclasses import dataclass
from functools import cached_property
from math import inf, isclose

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


# O que um cidadão valoriza. A ordem é a que se vê na ficha.
DESEJOS = ("trajecto", "emprego", "ar_verde", "servicos", "agua_luz")
EMPREGO = "emprego"  # destino que serve qualquer edifício com vagas


@dataclass(frozen=True)
class Perfil:
    """Um tipo de cidadão: o que valoriza e onde lhe interessa ir."""

    id: str
    nome: str
    pesos: dict[str, float]
    destinos: dict[str, float]

    @property
    def procura_emprego(self) -> bool:
        return EMPREGO in self.destinos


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

    @cached_property
    def perfis(self) -> dict[str, Perfil]:
        return {i: Perfil(id=i, **d) for i, d in self.dados["perfis"].items()}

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


def _validar_cidadaos(regras: Regras) -> None:
    """Os pesos somam 1, para a utilidade ficar entre 0 e 1. Os nomes têm de existir."""
    for perfil in regras.perfis.values():
        onde = f"jogo.toml, perfil {perfil.id}"
        if set(perfil.pesos) != set(DESEJOS) or min(perfil.pesos.values()) < 0:
            raise ErroConfiguracao(f"{onde}: os pesos são {', '.join(DESEJOS)}, de 0 a 1")
        if not isclose(sum(perfil.pesos.values()), 1):
            raise ErroConfiguracao(f"{onde}: os pesos têm de somar 1")
        if estranhos := set(perfil.destinos) - {EMPREGO, *regras.edificios}:
            raise ErroConfiguracao(f"{onde}: não existe o destino {sorted(estranhos)[0]!r}")
        if not all(0 <= valor <= 1 for valor in perfil.destinos.values()):
            raise ErroConfiguracao(f"{onde}: o valor de um destino vai de 0 a 1")
    chegada = regras["cidadaos"]["chegada"]
    if not chegada or not set(chegada) <= set(regras.perfis):
        raise ErroConfiguracao("jogo.toml: a chegada de [cidadaos] só pode ter perfis que existem")


def carregar_regras() -> Regras:
    pesquisa = carregar("ia").get("pesquisa", {})
    _validar_pesquisa(pesquisa)
    regras = Regras(carregar("jogo") | {"pesquisa": pesquisa})
    try:
        _ = regras.mapa, regras.edificios
        custos = [regras["ligacao"][c] for c in ("rua", "casa_nova")]
        custos += [regras["trajectos"][c] for c in ("rua", "rua_servida", "maximo")]
        _validar_cidadaos(regras)
    except (KeyError, TypeError) as erro:
        raise ErroConfiguracao(f"jogo.toml está incompleto: {erro}") from erro
    if min(custos) <= 0:
        raise ErroConfiguracao(
            "jogo.toml: os custos de [ligacao] e [trajectos] têm de ser maiores que 0"
        )
    return regras
