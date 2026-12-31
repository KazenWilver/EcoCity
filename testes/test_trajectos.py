import networkx as nx
import pytest

from ecocity.nucleo.trajectos import rede_de
from testes.fabrica import espelhar, habitada, montar

HABITACAO, INDUSTRIA = ("habitacao", (6, 5)), ("industria", (3, 7))


def test_anda_pelas_ruas_e_paga_2_por_passo():
    estado = habitada([HABITACAO, INDUSTRIA])
    trajecto = rede_de(estado, 0).trajecto((6, 5), (3, 7))
    inicio, *ruas, fim = trajecto.caminho
    assert (inicio, fim) == ((6, 5), (3, 7))
    assert set(ruas) <= estado.estradas
    assert trajecto.custo == 2 * (len(trajecto.caminho) - 1)


def test_nao_atravessa_edificios():
    # Em linha são 2 passos, mas o parque está no meio.
    estado = habitada([("habitacao", (5, 5)), ("parque", (6, 5)), ("comercio", (7, 5))])
    trajecto = rede_de(estado, 0).trajecto((5, 5), (7, 5))
    assert (6, 5) not in trajecto.caminho
    assert trajecto.custo == 2 * 4


def test_paragem_reduz_o_custo_so_na_propria_cidade():
    paragem = ("paragem", (5, 7))
    minha = habitada([HABITACAO, INDUSTRIA, paragem])
    dele = habitada([HABITACAO, INDUSTRIA], espelhar([paragem]))
    passos = len(rede_de(minha, 0).trajecto((6, 5), (3, 7)).caminho) - 1
    assert rede_de(minha, 0).trajecto((6, 5), (3, 7)).custo == passos
    assert rede_de(dele, 0).trajecto((6, 5), (3, 7)).custo == 2 * passos


def test_sem_ruas_nao_ha_trajecto():
    estado = montar([("habitacao", (0, 0)), ("escola", (3, 0))])
    assert rede_de(estado, 0).trajecto((0, 0), (3, 0)) is None


@pytest.mark.parametrize("paragens", [[], [("paragem", (2, 8))]])
def test_custo_igual_ao_do_networkx(paragens):
    cidade = [("habitacao", (0, 2)), ("escola", (7, 10)), ("parque", (1, 9)), ("eta", (7, 1))]
    estado = habitada(cidade + paragens)
    rede = rede_de(estado, 0)
    for _, origem in cidade:
        for _, destino in cidade:
            if origem == destino:
                continue
            passaveis = estado.estradas | {origem, destino}
            grafo = nx.DiGraph()
            for casa in passaveis:
                for v in rede.mapa.vizinhas(casa):
                    if v in passaveis:
                        grafo.add_edge(casa, v, weight=rede.custo(v))
            esperado = nx.dijkstra_path_length(grafo, origem, destino)
            assert rede.trajecto(origem, destino).custo == esperado
