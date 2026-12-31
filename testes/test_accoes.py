from copy import deepcopy
from dataclasses import replace

import pytest

from ecocity.nucleo.accoes import (
    AccaoIlegal,
    Construir,
    Demolir,
    Melhorar,
    Poupar,
    accoes_legais,
    aplicar_accao,
)
from ecocity.nucleo.estado import Cidade, Resultado
from testes.fabrica import INICIAL, REGRAS, habitada, montar

PRONTO = montar([("habitacao", (6, 5))], [("parque", (11, 0))])
SEM_DINHEIRO = replace(PRONTO, cidades=(Cidade(45), Cidade(600)))


def test_construir_paga_edificio_e_estrada():
    depois = aplicar_accao(INICIAL, Construir("parque_solar", (6, 3)))
    assert depois.cidades[0].saldo == 350 - 160 - 10
    assert depois.edificios[(6, 3)].dono == 0
    assert len(depois.estradas - INICIAL.estradas) == 2
    assert (depois.jogador, depois.turno) == (1, 1)


def test_a_cidade_vive_depois_do_segundo_jogador():
    depois = aplicar_accao(aplicar_accao(INICIAL, Poupar()), Poupar())
    assert (depois.jogador, depois.turno) == (0, 2)


def test_demolir_e_gratis_e_deixa_a_estrada():
    depois = aplicar_accao(PRONTO, Demolir((6, 5)))
    assert (6, 5) not in depois.edificios
    assert depois.cidades == PRONTO.cidades
    assert depois.estradas == PRONTO.estradas


@pytest.mark.parametrize(
    ("jogador", "accao"),
    [
        (0, Construir("eta", (6, 3))),
        (0, Demolir((6, 5))),
        (0, Poupar()),
        (1, Construir("eta", (13, 3))),  # as do jogador 2 também fazem viver o turno
        (1, Demolir((11, 0))),
        (1, Poupar()),
    ],
)
def test_o_estado_recebido_nao_muda(jogador, accao):
    estado = replace(PRONTO, jogador=jogador)
    copia = deepcopy(estado)
    assert aplicar_accao(estado, accao) != copia
    assert estado == copia


@pytest.mark.parametrize(
    ("estado", "accao", "motivo"),
    [
        (PRONTO, Construir("parque", (6, 5)), "ocupada"),
        (PRONTO, Construir("parque", (6, 6)), "ocupada"),
        (PRONTO, Construir("parque", (15, 3)), "adversário"),
        (PRONTO, Construir("parque", (9, 3)), "rio"),
        (PRONTO, Construir("parque", (20, 3)), "fora do mapa"),
        (PRONTO, Construir("castelo", (0, 0)), "castelo"),
        (SEM_DINHEIRO, Construir("parque", (7, 5)), "Custa 50 moedas e só tens 45"),
        (SEM_DINHEIRO, Construir("paragem", (6, 3)), "Custa 55 moedas e só tens 45"),
        (PRONTO, Demolir((0, 0)), "nenhum edifício"),
        (PRONTO, Demolir((11, 0)), "adversário"),
        (replace(PRONTO, resultado=Resultado("x", None)), Poupar(), "já acabou"),
    ],
)
def test_accoes_ilegais_dizem_o_motivo(estado, accao, motivo):
    with pytest.raises(AccaoIlegal, match=motivo):
        aplicar_accao(estado, accao)


def test_casa_sem_caminho_e_recusada():
    cercada = montar([("parque", (1, 0)), ("parque", (0, 1))])
    with pytest.raises(AccaoIlegal, match="caminho"):
        aplicar_accao(cercada, Construir("parque", (0, 0)))


@pytest.mark.parametrize("estado", [PRONTO, SEM_DINHEIRO, replace(PRONTO, jogador=1)])
def test_accoes_legais_sao_exactamente_as_que_se_podem_aplicar(estado):
    todas = [Poupar()]
    for casa in [(x, y) for x in range(20) for y in range(12)]:
        todas += [Demolir(casa), Melhorar(casa), *(Construir(t, casa) for t in REGRAS.edificios)]

    def aceite(accao):
        try:
            aplicar_accao(estado, accao)
        except AccaoIlegal:
            return False
        return True

    assert set(accoes_legais(estado)) == {a for a in todas if aceite(a)}


# Melhorar


def test_melhorar_paga_e_muda_os_numeros_so_daquele_edificio():
    estado = habitada([("industria", (6, 5)), ("industria", (6, 7))])
    depois = aplicar_accao(estado, Melhorar((6, 5)))
    melhoria = REGRAS.melhorias["industria"]
    assert depois.cidades[0].saldo == estado.cidades[0].saldo - melhoria.custo
    assert depois.dados((6, 5)) == melhoria.dados
    assert depois.dados((6, 7)) == REGRAS.edificios["industria"]
    assert depois.estradas == estado.estradas


def test_todos_os_edificios_se_melhoram_uma_so_vez():
    assert set(REGRAS.melhorias) == set(REGRAS.edificios)
    for tipo in REGRAS.edificios:
        melhorado = aplicar_accao(habitada([(tipo, (6, 5))]), Melhorar((6, 5)))
        melhorado = replace(melhorado, jogador=0)
        assert melhorado.edificios[(6, 5)].melhorado
        with pytest.raises(AccaoIlegal, match="já está melhorado"):
            aplicar_accao(melhorado, Melhorar((6, 5)))


def test_so_se_melhora_o_que_e_nosso_e_com_dinheiro():
    estado = habitada([("escola", (6, 5))], [("escola", (13, 5))])
    pobre = replace(estado, cidades=(Cidade(10), Cidade(10)))
    for onde, casa, motivo in (
        (estado, (13, 5), "adversário"),
        (estado, (5, 5), "nenhum edifício"),
        (pobre, (6, 5), "Custa 60 moedas e só tens 10"),
    ):
        with pytest.raises(AccaoIlegal, match=motivo):
            aplicar_accao(onde, Melhorar(casa))


def test_o_predio_enche_se_logo_e_demolir_leva_a_melhoria():
    estado = habitada([("habitacao", (6, 5))], turno=5)
    depois = aplicar_accao(estado, Melhorar((6, 5)))
    assert (len(estado.cidades[0].moradores), len(depois.cidades[0].moradores)) == (4, 7)
    limpo = aplicar_accao(replace(depois, jogador=0), Demolir((6, 5)))
    assert (6, 5) not in limpo.edificios
