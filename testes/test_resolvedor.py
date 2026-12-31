"""O resolvedor em problemas que não são do jogo."""

import random
from itertools import product

import pytest

from ecocity.csp.problema import Problema, Restricao, binaria
from ecocity.csp.resolvedor import resolver

FRONTEIRAS = [
    ("WA", "NT"), ("WA", "SA"), ("NT", "SA"), ("NT", "Q"), ("SA", "Q"),
    ("SA", "NSW"), ("SA", "V"), ("Q", "NSW"), ("NSW", "V"),
]  # fmt: skip
CORES = ("vermelho", "verde", "azul")


def diferentes(a, b):
    return a != b


def mapa(fronteiras, regioes, cores):
    restricoes = tuple(binaria("cor", a, b, diferentes) for a, b in fronteiras)
    return Problema(dict.fromkeys(regioes, tuple(cores)), restricoes)


def australia(cores):
    return mapa(FRONTEIRAS, ("WA", "NT", "SA", "Q", "NSW", "V", "T"), cores)


def solucoes_por_forca_bruta(problema):
    combinacoes = product(*problema.dominios.values())
    todas = (dict(zip(problema.dominios, c, strict=True)) for c in combinacoes)
    return [a for a in todas if not problema.violadas(a)]


def problema_ao_acaso(acaso):
    """Relações binárias sorteadas e um limite para a soma, com 4 variáveis."""
    dominios = {v: tuple(range(acaso.randint(1, 5))) for v in "abcd"}
    restricoes = []
    for a, b in ("ab", "ac", "ad", "bc", "bd", "cd"):
        pares = product(dominios[a], dominios[b])
        aceites = {p for p in pares if acaso.random() < 0.45}
        restricoes.append(binaria(a + b, a, b, lambda x, y, s=aceites: (x, y) in s))
    limite = acaso.randint(2, 12)
    restricoes.append(Restricao("soma", tuple("abcd"), lambda t: sum(t.values()) <= limite))
    return Problema(dominios, tuple(restricoes))


def test_australia_com_3_cores_tem_solucao():
    solucao = resolver(australia(CORES)).solucao
    assert len(solucao) == 7
    assert all(solucao[a] != solucao[b] for a, b in FRONTEIRAS)


def test_australia_com_2_cores_e_impossivel():
    resposta = resolver(australia(CORES[:2]))
    assert resposta.solucao is None
    assert not resposta.desistiu  # viu tudo: está provado


def test_exemplo_dos_slides_com_4_cores():
    problema = mapa(["AB", "AC", "BD"], "ABCD", (*CORES, "amarelo"))
    solucao = resolver(problema).solucao
    assert not problema.violadas(solucao)


def test_encontra_solucao_so_quando_a_forca_bruta_encontra():
    acaso, com_solucao = random.Random(5), 0
    for _ in range(300):
        problema = problema_ao_acaso(acaso)
        certas = solucoes_por_forca_bruta(problema)
        solucao = resolver(problema).solucao
        assert solucao in certas if certas else solucao is None
        com_solucao += bool(certas)
    assert 60 < com_solucao < 240  # os dois casos foram bem testados


def test_desistir_nao_e_o_mesmo_que_nao_haver_solucao():
    resposta = resolver(australia(CORES[:2]), max_nos=3)
    assert resposta.solucao is None
    assert resposta.desistiu
    assert resposta.nos == 3


def test_problema_sem_variaveis_ja_esta_resolvido():
    assert resolver(Problema({}, ())).solucao == {}


@pytest.mark.parametrize("vazia", ["WA", "T"])
def test_dominio_vazio_nao_tem_solucao(vazia):
    problema = australia(CORES)
    problema = Problema(problema.dominios | {vazia: ()}, problema.restricoes)
    assert resolver(problema).solucao is None
