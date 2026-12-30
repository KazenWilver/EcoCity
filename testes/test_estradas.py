from dataclasses import replace

from ecocity.nucleo.estado import Edificio, estado_inicial
from ecocity.nucleo.estradas import estrada_nova, explorar
from ecocity.nucleo.regras import carregar_regras

INICIAL = estado_inicial(carregar_regras())
MAPA = INICIAL.regras.mapa


def _ligar(estado, jogador, casa):
    return estrada_nova(estado, explorar(estado, jogador), casa)


def test_ao_lado_da_rua_nao_precisa_de_estrada():
    assert _ligar(INICIAL, 0, (6, 5)) == []


def test_a_tres_casas_precisa_de_duas_de_estrada():
    assert len(_ligar(INICIAL, 0, (6, 3))) == 2


def test_contorna_os_edificios():
    muro = {(x, 5): Edificio("parque", 0) for x in range(4, 8)}
    estado = replace(INICIAL, edificios=muro)
    # A direito seriam 2 casas; pela margem são 4: (8,5) (8,4) (7,4) e (7,3) ou (6,4).
    assert len(_ligar(estado, 0, (6, 3))) == 4


def test_casa_fechada_nao_tem_caminho():
    muro = {c: Edificio("parque", 0) for c in [(1, 0), (0, 1)]}
    assert _ligar(replace(INICIAL, edificios=muro), 0, (0, 0)) is None


def test_nao_passa_pelo_distrito_do_adversario():
    alcancadas = explorar(INICIAL, 0)
    assert all(MAPA.pode_construir(0, c) for c in alcancadas)
    assert len(alcancadas) == 96 + 24 - 5  # tudo menos as ruas dessas zonas


def test_os_dois_lados_tem_estradas_em_espelho():
    esquerda = explorar(INICIAL, 0)
    direita = explorar(INICIAL, 1)
    for casa in esquerda:
        if casa[0] < 8:
            caminho = estrada_nova(INICIAL, esquerda, casa)
            espelhado = estrada_nova(INICIAL, direita, MAPA.espelho(casa))
            assert [MAPA.espelho(c) for c in caminho] == espelhado
