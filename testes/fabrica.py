"""Ajudas para montar cidades nos testes sem jogar a partida toda."""

from dataclasses import replace

from ecocity.agentes.populacao import povoar
from ecocity.nucleo.estado import Edificio, Estado, estado_inicial
from ecocity.nucleo.estradas import casas_novas, procurar_estrada
from ecocity.nucleo.regras import carregar_regras

REGRAS = carregar_regras()
INICIAL = estado_inicial(REGRAS)


def montar(jogador_1=(), jogador_2=(), **campos) -> Estado:
    """``montar([("habitacao", (6, 5))], turno=4)``: os edifícios já estão no mapa."""
    edificios = {casa: Edificio(tipo, 0) for tipo, casa in jogador_1}
    edificios |= {casa: Edificio(tipo, 1) for tipo, casa in jogador_2}
    return replace(INICIAL, edificios=edificios, **campos)


def habitada(jogador_1=(), jogador_2=(), **campos) -> Estado:
    """Como ``montar``, mas com ruas até todos os edifícios e com moradores."""
    estado = montar(jogador_1, jogador_2, **campos)
    for casa, edificio in estado.edificios.items():
        novas = casas_novas(estado, procurar_estrada(estado, edificio.dono, casa))
        estado = replace(estado, estradas=estado.estradas.union(novas))
    return povoar(povoar(estado, 0), 1)


def espelhar(lista):
    return [(tipo, REGRAS.mapa.espelho(casa)) for tipo, casa in lista]
