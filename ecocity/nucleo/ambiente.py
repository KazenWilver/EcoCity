"""Poluição do ar, que depende da distância, e saúde do rio, que tem memória."""

from ecocity.nucleo.estado import Estado
from ecocity.nucleo.mapa import Casa, Zona, distancia


def poluicao_em(estado: Estado, casa: Casa) -> float:
    """Poluição que chega a uma casa, das duas cidades. Nunca é negativa."""
    alcance = estado.regras["ar"]["alcance"]
    total = 0.0
    for origem, edificio in estado.edificios.items():
        emissao = estado.regras.edificios[edificio.tipo].poluicao
        passos = distancia(casa, origem)
        if emissao and passos < alcance:
            total += emissao * (1 - passos / alcance)
    return max(0.0, total)


def qualidade_ar(estado: Estado, casa: Casa) -> float:
    """De 0 (irrespirável) a 100 (limpo)."""
    perda = estado.regras["ar"]["perda_por_unidade"] * poluicao_em(estado, casa)
    return max(0.0, 100.0 - perda)


def poluicao_total(estado: Estado) -> int:
    """Emissões menos absorção das duas cidades; é o que chega ao rio."""
    tipos = estado.regras.edificios
    return max(0, sum(tipos[e.tipo].poluicao for e in estado.edificios.values()))


def rio_seguinte(estado: Estado) -> float:
    """Saúde do rio depois de mais um turno."""
    regras, mapa = estado.regras["rio"], estado.regras.mapa
    mangais = sum(
        e.tipo == "parque" and mapa.zona(casa) is Zona.MARGEM
        for casa, e in estado.edificios.items()
    )
    variacao = (
        regras["recuperacao"]
        + regras["recuperacao_mangal"] * mangais
        - regras["dano_poluicao"] * poluicao_total(estado)
    )
    return min(100.0, max(0.0, estado.rio + variacao))
