import pytest

from ecocity.nucleo.ambiente import poluicao_em, qualidade_ar, rio_seguinte
from testes.fabrica import espelhar, montar

SUJA = [("industria", (0, 0)), ("central_gasoleo", (0, 1))]
MANGAIS = [("parque", (8, 0)), ("parque", (8, 1))]


def test_exemplo_do_ar_em_decisoes():
    central = ("central_gasoleo", (2, 2))
    assert qualidade_ar(montar([central]), (4, 2)) == 52
    assert qualidade_ar(montar([central, ("parque", (4, 1))]), (4, 2)) == 88


def test_a_poluicao_acaba_no_alcance():
    estado = montar([("central_gasoleo", (0, 0))])
    assert poluicao_em(estado, (3, 0)) == 2
    assert poluicao_em(estado, (4, 0)) == 0


def test_a_poluicao_atravessa_o_rio():
    estado = montar([("central_gasoleo", (8, 0))])
    assert poluicao_em(estado, (11, 0)) > 0


def test_parques_sozinhos_nao_dao_poluicao_negativa():
    assert poluicao_em(montar([("parque", (0, 0))]), (0, 1)) == 0


@pytest.mark.parametrize(("extra", "esperado"), [([], 75.4), (MANGAIS, 79.0)])
def test_exemplo_do_rio_em_decisoes(extra, esperado):
    estado = montar(SUJA + extra, espelhar(SUJA), rio=80)
    assert rio_seguinte(estado) == pytest.approx(esperado)


def test_o_rio_fica_entre_0_e_100():
    assert rio_seguinte(montar(rio=100)) == 100
    assert rio_seguinte(montar(SUJA, espelhar(SUJA), rio=1)) == 0
