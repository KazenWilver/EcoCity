import pytest

from ecocity.nucleo.balanco import balanco
from ecocity.nucleo.simulacao import receita
from testes.fabrica import habitada, montar

DUAS_HABITACOES = [("habitacao", (6, 5)), ("habitacao", (5, 5))]


def test_exemplo_da_economia_em_decisoes():
    estado = habitada([*DUAS_HABITACOES, ("comercio", (7, 5))], turno=4)
    assert receita(estado, 0) == 28
    assert receita(estado, 1) == 0


def test_lugares_a_mais_ficam_vazios():
    estado = habitada([*DUAS_HABITACOES, ("habitacao", (7, 5))], turno=4)
    contas = balanco(estado, 0)
    assert (contas.lugares, contas.moradores) == (12, 9)


def test_energia_separa_oferta_procura_e_renovavel():
    estado = montar([("central_gasoleo", (0, 0)), ("parque_solar", (0, 1)), ("industria", (0, 2))])
    contas = balanco(estado, 0)
    assert (contas.energia_oferta, contas.energia_renovavel, contas.energia_procura) == (26, 10, 4)


@pytest.mark.parametrize(("rio", "agua"), [(100, 14), (50, 14), (25, 7), (0, 0)])
def test_rio_degradado_da_menos_agua(rio, agua):
    assert balanco(montar([("eta", (7, 5))], rio=rio), 0).agua_oferta == agua
