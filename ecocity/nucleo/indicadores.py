"""Os seis indicadores, de 0 a 100, e o Índice de Desenvolvimento Sustentável (IDS)."""

from dataclasses import astuple, dataclass

from ecocity.agentes.cidadao import bairros
from ecocity.nucleo.balanco import cobertura
from ecocity.nucleo.estado import Estado


@dataclass(frozen=True)
class Indicadores:
    habitacao: float
    transportes: float
    agua: float
    energia: float
    espacos_verdes: float
    qualidade_vida: float


def _media(valores: list[float]) -> float:
    return sum(valores) / len(valores)


def indicadores(estado: Estado, jogador: int) -> Indicadores:
    cidade = bairros(estado, jogador)
    contas = cidade.contas
    if contas.moradores == 0:
        return Indicadores(0.0, 0.0, 0.0, 0.0, 0.0, 0.0)

    escolhas = [d.escolhida for d in cidade.decisoes]
    renovavel = contas.energia_renovavel / contas.energia_oferta if contas.energia_oferta else 0.0
    bonus = estado.regras["indicadores"]["bonus_renovavel"]
    # Quem saiu conta zero nas médias por pessoa. Senão, subiam com cada saída.
    vieram = contas.moradores + estado.cidades[jogador].sairam
    notas = (
        cobertura(contas.lugares, contas.procura_habitacao),
        sum(e.notas["trajecto"] for e in escolhas) / vieram,
        contas.cobertura_agua,
        contas.cobertura_energia * (1 - bonus + bonus * renovavel),
        _media([cidade.ar_verde(h) for h in cidade.lugares]),
        sum(e.utilidade for e in escolhas) / vieram,
    )
    # O corte em 0 e 100 só apanha erros de arredondamento.
    return Indicadores(*(min(100.0, max(0.0, 100 * n)) for n in notas))


def combinar(valores: Indicadores, peso_media: float, peso_minimo: float) -> float:
    lista = astuple(valores)
    return peso_media * sum(lista) / len(lista) + peso_minimo * min(lista)


def ids(estado: Estado, jogador: int) -> float:
    """IDS = 0,7 × média + 0,3 × pior indicador."""
    return combinar(indicadores(estado, jogador), **estado.regras["ids"])
