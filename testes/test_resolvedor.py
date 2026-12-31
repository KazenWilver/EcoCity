"""O resolvedor em problemas que não são do jogo."""

import random
from itertools import product

import pytest

from ecocity.csp.problema import Problema, Restricao, binaria
from ecocity.csp.resolvedor import consistencia_de_arcos, resolver, verificar_futuras

FRONTEIRAS = [
    ("WA", "NT"), ("WA", "SA"), ("NT", "SA"), ("NT", "Q"), ("SA", "Q"),
    ("SA", "NSW"), ("SA", "V"), ("Q", "NSW"), ("NSW", "V"),
]  # fmt: skip
CORES = ("vermelho", "verde", "azul")

# Todas as formas de ligar e desligar as ajudas.
AJUDAS = ("mrv", "forward_checking", "ac3")
COMBINACOES = [dict(zip(AJUDAS, c, strict=True)) for c in product((False, True), repeat=3)]
SIMPLES, COMPLETO = COMBINACOES[0], COMBINACOES[-1]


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


@pytest.mark.parametrize("ajudas", COMBINACOES)
def test_australia_com_3_cores_tem_solucao(ajudas):
    solucao = resolver(australia(CORES), **ajudas).solucao
    assert len(solucao) == 7
    assert all(solucao[a] != solucao[b] for a, b in FRONTEIRAS)


@pytest.mark.parametrize("ajudas", COMBINACOES)
def test_australia_com_2_cores_e_impossivel(ajudas):
    resposta = resolver(australia(CORES[:2]), **ajudas)
    assert resposta.solucao is None
    assert not resposta.desistiu  # viu tudo: está provado


def test_exemplo_dos_slides_com_4_cores():
    problema = mapa(["AB", "AC", "BD"], "ABCD", (*CORES, "amarelo"))
    solucao = resolver(problema).solucao
    assert not problema.violadas(solucao)


@pytest.mark.parametrize("ajudas", COMBINACOES)
def test_encontra_solucao_so_quando_a_forca_bruta_encontra(ajudas):
    acaso, com_solucao = random.Random(5), 0
    for _ in range(300):
        problema = problema_ao_acaso(acaso)
        certas = solucoes_por_forca_bruta(problema)
        solucao = resolver(problema, **ajudas).solucao
        assert solucao in certas if certas else solucao is None
        com_solucao += bool(certas)
    assert 60 < com_solucao < 240  # os dois casos foram bem testados


def test_forward_checking_do_exemplo_dos_slides():
    """Se A = vermelho, então B e C perdem o vermelho. D não é vizinho de A."""
    problema = mapa(["AB", "AC", "BD"], "ABCD", CORES)
    dominios = verificar_futuras(problema, {"A": "vermelho"}, problema.dominios, "A")
    assert dominios == {"A": CORES, "B": ("verde", "azul"), "C": ("verde", "azul"), "D": CORES}


def test_mrv_escolhe_a_variavel_com_menos_valores():
    """C só aceita um valor. Sem MRV, A fica com ele e é preciso voltar atrás."""
    problema = mapa(["AC", "BC"], "ABC", CORES)
    problema = Problema(problema.dominios | {"C": ("vermelho",)}, problema.restricoes)
    com = resolver(problema, mrv=True, forward_checking=False, ac3=False)
    sem = resolver(problema, **SIMPLES)
    assert list(com.solucao) == ["C", "A", "B"]
    assert (com.retrocessos, sem.retrocessos) == (0, 5)


def test_ac3_ve_o_que_o_forward_checking_nao_ve():
    """Com 2 cores, WA = vermelho deixa NT e SA só com verde, e são vizinhos."""
    problema = australia(CORES[:2])
    dominios = verificar_futuras(problema, {"WA": "vermelho"}, problema.dominios, "WA")
    assert dominios["NT"] == dominios["SA"] == ("verde",)
    assert consistencia_de_arcos(problema, dominios, ("WA", "NT", "SA")) is None
    com = resolver(problema, mrv=False, forward_checking=True, ac3=True)
    sem = resolver(problema, mrv=False, forward_checking=True, ac3=False)
    assert (com.nos, sem.nos) == (2, 4)  # uma tentativa por cor de WA, e mais nada


def test_ac3_sozinho_nao_prova_que_e_impossivel():
    """Antes de atribuir, cada cor tem sempre um par: é preciso procurar."""
    problema = australia(CORES[:2])
    assert (
        consistencia_de_arcos(problema, problema.dominios, problema.dominios) == problema.dominios
    )


def test_ac3_propaga_de_vizinho_em_vizinho():
    """A < B < C, de 1 a 3: só fica um valor em cada uma, sem atribuir nada."""
    menor = [binaria("menor", a, b, lambda x, y: x < y) for a, b in ("AB", "BC")]
    problema = Problema(dict.fromkeys("ABC", (1, 2, 3)), tuple(menor))
    assert consistencia_de_arcos(problema, problema.dominios, "ABC") == {
        "A": (1,),
        "B": (2,),
        "C": (3,),
    }


def test_ajudas_gastam_menos_nos_em_media():
    acaso = random.Random(8)
    problemas = [problema_ao_acaso(acaso) for _ in range(200)]
    nos = [sum(resolver(p, **ajudas).nos for p in problemas) for ajudas in (SIMPLES, COMPLETO)]
    assert nos[1] < nos[0] / 2


def test_exemplo_da_jogada_completa():
    """DECISOES.md, secção 3.3: indústria, habitação e solar nas casas 1, 2, 3 e 5."""
    casas = {"I": (3, 1, 2, 5), "H": (1, 2, 3, 5), "S": (1, 2, 3, 5)}
    espaco = [binaria("espaço", a, b, diferentes) for a, b in ("IH", "IS", "HS")]
    longe = binaria("poluição", "I", "H", lambda i, h: abs(i - h) >= 3)
    problema = Problema(casas, (*espaco, longe))
    com = resolver(problema, mrv=False, forward_checking=True, ac3=False)
    assert com.solucao == {"I": 1, "H": 5, "S": 2}
    assert (com.nos, resolver(problema, **SIMPLES).nos, resolver(problema).nos) == (4, 12, 3)


def test_desistir_nao_e_o_mesmo_que_nao_haver_solucao():
    resposta = resolver(australia(CORES[:2]), **SIMPLES, max_nos=3)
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
