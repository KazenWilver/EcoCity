from dataclasses import astuple

import pytest

from ecocity.agentes.aleatorio import Aleatorio
from ecocity.nucleo.estado import Estado
from ecocity.nucleo.indicadores import ids, indicadores
from ecocity.nucleo.mapa import Casa
from ecocity.nucleo.partida import jogar
from testes.fabrica import REGRAS


def _partida(semente: int) -> list[Estado]:
    return list(jogar(REGRAS, (Aleatorio(f"{semente}-a"), Aleatorio(f"{semente}-b"))))


def _alcancadas(estado: Estado) -> set[Casa]:
    por_ver, vistas = [next(iter(estado.estradas))], set()
    while por_ver:
        casa = por_ver.pop()
        if casa not in vistas:
            vistas.add(casa)
            por_ver += [v for v in REGRAS.mapa.vizinhas(casa) if v in estado.estradas]
    return vistas


@pytest.mark.parametrize("inicio", [0, 250, 500, 750])
def test_1000_partidas_aleatorias_acabam_com_valores_validos(inicio):
    """Quatro blocos de 250, para poderem correr em processos separados."""
    for semente in range(inicio, inicio + 250):
        final = _partida(semente)[-1]
        assert final.resultado
        assert final.turno <= REGRAS.turnos
        for jogador in (0, 1):
            notas = astuple(indicadores(final, jogador))
            assert all(0 <= n <= 100 for n in (*notas, ids(final, jogador), final.rio))


@pytest.mark.parametrize("semente", range(20))
def test_em_cada_momento_a_cidade_e_coerente(semente):
    for estado in _partida(semente):
        assert _alcancadas(estado) == estado.estradas  # rede toda ligada
        assert not estado.estradas & estado.edificios.keys()
        for casa, edificio in estado.edificios.items():
            assert REGRAS.mapa.pode_construir(edificio.dono, casa)
            assert any(v in estado.estradas for v in REGRAS.mapa.vizinhas(casa))
        for jogador in (0, 1):
            assert all(0 <= n <= 100 for n in astuple(indicadores(estado, jogador)))


def test_a_mesma_semente_da_a_mesma_partida():
    assert _partida(7) == _partida(7)
    assert _partida(7)[-1] != _partida(8)[-1]
