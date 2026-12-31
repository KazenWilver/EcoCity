import pytest

from ecocity.nucleo.estado import Cidade
from ecocity.nucleo.simulacao import verificar_fim, viver_turno
from testes.fabrica import espelhar, habitada, montar

HABITACAO = [("habitacao", (6, 5))]
FALIDA, SAUDAVEL = Cidade(-50, 3), Cidade(10)


def test_turno_cobra_impostos_e_avanca():
    depois = viver_turno(habitada(HABITACAO))
    assert depois.turno == 2
    assert [c.saldo for c in depois.cidades] == [600 + 3 * 4 - 1, 600]


def test_saldo_negativo_conta_turnos_seguidos():
    clinica = [("clinica", (0, 0))]
    depois = viver_turno(montar(clinica, cidades=(Cidade(1, 1), Cidade(5, 2))))
    assert depois.cidades == (Cidade(-2, 2), Cidade(5, 0))


@pytest.mark.parametrize(
    ("cidades", "rio", "motivo", "vencedor"),
    [
        ((FALIDA, SAUDAVEL), 50, "Falência", 1),
        ((SAUDAVEL, FALIDA), 50, "Falência", 0),
        ((FALIDA, FALIDA), 50, "Falência", None),
        ((FALIDA, SAUDAVEL), 0, "O rio morreu", None),
    ],
)
def test_derrotas(cidades, rio, motivo, vencedor):
    resultado = verificar_fim(montar(cidades=cidades, rio=rio))
    assert (resultado.motivo, resultado.vencedor) == (motivo, vencedor)


def test_no_ultimo_turno_ganha_o_maior_ids():
    assert verificar_fim(habitada(HABITACAO, turno=19)) is None
    assert verificar_fim(habitada(HABITACAO, turno=20)).vencedor == 0
    assert verificar_fim(habitada((), espelhar(HABITACAO), turno=20)).vencedor == 1


def test_cidades_iguais_empatam():
    resultado = verificar_fim(habitada(HABITACAO, espelhar(HABITACAO), turno=20))
    assert (resultado.motivo, resultado.vencedor) == ("Fim dos turnos", None)
