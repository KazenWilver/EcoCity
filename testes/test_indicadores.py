from dataclasses import astuple, replace

import pytest

from ecocity.nucleo.indicadores import Indicadores, combinar, ids, indicadores
from testes.fabrica import REGRAS, espelhar, montar

BAIRRO = [
    ("habitacao", (6, 5)),
    ("habitacao", (5, 5)),
    ("comercio", (7, 5)),
    ("industria", (0, 6)),
    ("parque_solar", (4, 7)),
    ("eta", (7, 7)),
    ("parque", (6, 4)),
]


@pytest.mark.parametrize(
    ("valores", "esperado"), [((90, 90, 90, 90, 90, 20), 60.8), ((75,) * 6, 75.0)]
)
def test_exemplos_de_ids_do_plano(valores, esperado):
    assert round(combinar(Indicadores(*valores), **REGRAS["ids"]), 1) == esperado


def test_cidade_sem_moradores_vale_zero():
    assert ids(montar(), 0) == 0
    assert ids(montar([("parque_solar", (0, 0)), ("eta", (0, 1))]), 0) == 0


def test_habitacao_compara_lugares_com_procura():
    # Turno 4: 4 lugares para 8 pessoas.
    assert indicadores(montar([("habitacao", (6, 5))], turno=4), 0).habitacao == 50


def test_trajecto_curto_e_paragem_ajudam():
    casa = ("habitacao", (6, 5))
    longe = indicadores(montar([casa, ("comercio", (0, 5))]), 0).transportes
    perto = indicadores(montar([casa, ("comercio", (3, 5))]), 0).transportes
    assert (longe, perto) == (50, 75)
    # A paragem dá 1 emprego a 1 casa: 3 pessoas fazem metade de 6 e uma metade de 1.
    com_paragem = montar([casa, ("comercio", (0, 5)), ("paragem", (6, 4))])
    esperado = 100 * (3 * (1 - 3 / 12) + (1 - 0.5 / 12)) / 4
    assert indicadores(com_paragem, 0).transportes == pytest.approx(esperado)


def test_sem_emprego_nao_ha_trajecto():
    assert indicadores(montar([("habitacao", (6, 5))]), 0).transportes == 0


def test_exemplo_da_energia_em_decisoes():
    # Consumo pequeno, para sobrar energia: só conta a fracção renovável, 20/36.
    cidade = [("habitacao", (6, 5)), ("central_gasoleo", (0, 0))]
    cidade += [("parque_solar", (0, 1)), ("parque_solar", (0, 2))]
    assert indicadores(montar(cidade), 0).energia == pytest.approx(91.1, abs=0.05)


def test_clinica_so_conta_perto():
    base = indicadores(montar(BAIRRO), 0).qualidade_vida
    perto = indicadores(montar([*BAIRRO, ("clinica", (5, 4))]), 0).qualidade_vida
    longe = indicadores(montar([*BAIRRO, ("clinica", (0, 0))]), 0).qualidade_vida
    assert perto > base
    assert perto > longe


def test_mapa_e_justo_para_os_dois_lados():
    estado = montar(BAIRRO, espelhar(BAIRRO), turno=4)
    assert ids(estado, 0) > 0
    assert astuple(indicadores(estado, 0)) == pytest.approx(astuple(indicadores(estado, 1)))


def test_rio_degradado_baixa_a_agua():
    estado = montar([("habitacao", (6, 5)), ("eta", (7, 7))])
    assert indicadores(estado, 0).agua == 100
    # A ETA dá 14 × 5/50 = 1,4 para uma procura de 2.
    assert indicadores(replace(estado, rio=5), 0).agua == pytest.approx(70)
