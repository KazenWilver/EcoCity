import random

from ecocity.csp.conflitos import conflitos_minimos
from ecocity.csp.problema import Problema, binaria
from testes.test_resolvedor import CORES, australia


def rainhas(n):
    """O exemplo dos slides: uma rainha por coluna, e o valor é a linha."""

    def nao_se_atacam(distancia):
        return lambda x, y: x != y and abs(x - y) != distancia

    pares = [(a, b) for a in range(n) for b in range(a + 1, n)]
    restricoes = tuple(binaria("ataque", a, b, nao_se_atacam(b - a)) for a, b in pares)
    return Problema(dict.fromkeys(range(n), tuple(range(n))), restricoes)


def test_resolve_as_8_rainhas():
    problema = rainhas(8)
    respostas = [conflitos_minimos(problema, random.Random(s), 1000) for s in range(20)]
    encontradas = [r.solucao for r in respostas if r.solucao]
    assert len(encontradas) >= 18  # pode ficar presa: não há garantia
    assert not any(problema.violadas(s) for s in encontradas)


def test_num_caso_impossivel_so_para_por_cansaco():
    resposta = conflitos_minimos(australia(CORES[:2]), random.Random(1), 200)
    assert resposta.solucao is None
    assert resposta.passos == 200


def test_a_mesma_semente_da_a_mesma_resposta():
    respostas = [conflitos_minimos(rainhas(8), random.Random(4), 1000) for _ in range(2)]
    assert respostas[0] == respostas[1]


def test_dominio_vazio():
    assert conflitos_minimos(Problema({"a": ()}, ()), random.Random(1), 9).solucao is None
