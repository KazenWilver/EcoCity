from collections import Counter

import pytest

from ecocity.nucleo.mapa import Zona, distancia
from ecocity.nucleo.regras import carregar_regras

MAPA = carregar_regras().mapa
CASAS = [(x, y) for x in range(MAPA.colunas) for y in range(MAPA.linhas)]


def test_tamanho_das_zonas_e_o_do_plano():
    contagem = Counter(MAPA.zona(c) for c in CASAS)
    assert contagem == {Zona.DISTRITO_1: 96, Zona.DISTRITO_2: 96, Zona.MARGEM: 24, Zona.RIO: 24}


@pytest.mark.parametrize(
    ("casa", "jogador_1", "jogador_2"),
    [
        ((7, 0), True, False),
        ((8, 0), True, True),
        ((9, 0), False, False),
        ((10, 0), False, False),
        ((11, 0), True, True),
        ((12, 0), False, True),
        ((-1, 0), False, False),
        ((0, 12), False, False),
    ],
)
def test_quem_pode_construir(casa, jogador_1, jogador_2):
    assert MAPA.pode_construir(0, casa) is jogador_1
    assert MAPA.pode_construir(1, casa) is jogador_2


def test_ruas_iniciais_atravessam_o_rio_e_sao_um_espelho():
    ruas = MAPA.ruas_iniciais()
    assert ruas == {(x, 6) for x in range(5, 15)}
    assert ruas == {MAPA.espelho(r) for r in ruas}


def test_distancia_conta_passos():
    assert distancia((0, 0), (3, 4)) == 7


def test_so_o_solar_e_renovavel():
    tipos = carregar_regras().edificios.values()
    assert [t.id for t in tipos if t.renovavel] == ["parque_solar"]
