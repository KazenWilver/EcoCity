"""Poluição do ar, que depende da distância, e saúde do rio, que tem memória."""

from ecocity.nucleo.estado import Estado
from ecocity.nucleo.eventos import activos
from ecocity.nucleo.mapa import Casa, Zona, distancia


def _emissoes(estado: Estado) -> list[tuple[Casa, int]]:
    """Só os edifícios que poluem ou limpam. Faz-se uma vez por estado."""
    if "emissoes" not in estado.memo:
        todas = ((casa, estado.dados(casa).poluicao) for casa in estado.edificios)
        estado.memo["emissoes"] = [par for par in todas if par[1]]
    return estado.memo["emissoes"]


def poluicao_em(estado: Estado, casa: Casa) -> float:
    """Poluição que chega a uma casa, das duas cidades. Nunca é negativa."""
    alcance = estado.regras["ar"]["alcance"]
    total = 0.0
    for origem, emissao in _emissoes(estado):
        passos = distancia(casa, origem)
        if passos < alcance:
            total += emissao * (1 - passos / alcance)
    return max(0.0, total)


def qualidade_ar(estado: Estado, casa: Casa) -> float:
    """De 0 (irrespirável) a 100 (limpo)."""
    perda = estado.regras["ar"]["perda_por_unidade"] * poluicao_em(estado, casa)
    return max(0.0, 100.0 - perda)


def poluicao_da_cidade(estado: Estado, jogador: int) -> int:
    """O que uma cidade emite, menos o que limpa. Pode ser negativo."""
    return sum(e for casa, e in _emissoes(estado) if estado.edificios[casa].dono == jogador)


def poluicao_total(estado: Estado) -> int:
    """Emissões menos absorção das duas cidades; é o que chega ao rio."""
    return max(0, sum(emissao for _, emissao in _emissoes(estado)))


def _ritmo_do_rio(estado: Estado) -> float:
    """Pontos que o rio ganha ou perde por turno com os edifícios que há, sem contar eventos."""
    regras, mapa = estado.regras["rio"], estado.regras.mapa
    mangais = sum(
        e.tipo == "parque" and mapa.zona(casa) is Zona.MARGEM
        for casa, e in estado.edificios.items()
    )
    return (
        regras["recuperacao"]
        + regras["recuperacao_mangal"] * mangais
        - regras["dano_poluicao"] * poluicao_total(estado)
    )


def rio_seguinte(estado: Estado) -> float:
    """Saúde do rio depois de mais um turno."""
    variacao = _ritmo_do_rio(estado) + sum(evento.rio for evento in activos(estado))
    return min(100.0, max(0.0, estado.rio + variacao))


def rio_no_fim(estado: Estado) -> float:
    """Onde o rio chega no fim da partida, se ninguém construir mais nada.

    Pode dar menos do que zero: assim ainda se distingue um rio perdido de um rio quase salvo.
    """
    faltam = 0 if estado.resultado else estado.regras.turnos - estado.turno + 1
    return min(100.0, estado.rio + faltam * _ritmo_do_rio(estado))
