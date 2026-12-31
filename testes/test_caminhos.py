"""Os algoritmos, sem o jogo: exemplos dos slides e comparação com o NetworkX."""

import random

import networkx
import pytest

from ecocity.pesquisa.caminhos import PRIORIDADES, procurar


def resolver(grafo, inicio, fim, algoritmo, **opcoes):
    """``grafo`` é ``{no: {vizinho: custo}}``."""
    return procurar(
        inicio, lambda no: no == fim, lambda no: grafo.get(no, {}).items(), algoritmo, **opcoes
    )


def nos_dois_sentidos(arestas):
    grafo = {}
    for a, b, custo in arestas:
        grafo.setdefault(a, {})[b] = custo
        grafo.setdefault(b, {})[a] = custo
    return grafo


ARVORE = {"A": {"B": 1, "C": 1}, "B": {"D": 1, "E": 1}, "C": {"F": 1, "G": 1}}


@pytest.mark.parametrize(("algoritmo", "ordem"), [("bfs", "ABCDEFG"), ("dfs", "ABDECFG")])
def test_ordem_de_visita_na_arvore(algoritmo, ordem):
    pesquisa = resolver(ARVORE, "A", "G", algoritmo)
    assert "".join(pesquisa.explorados) == ordem
    assert pesquisa.caminho == ("A", "C", "G")


def test_bfs_da_o_caminho_com_menos_passos_e_nao_o_mais_barato():
    grafo = {"S": {"A": 1, "G": 10}, "A": {"G": 1}}
    pesquisa = resolver(grafo, "S", "G", "bfs")
    assert (pesquisa.caminho, pesquisa.custo) == (("S", "G"), 10)


def test_ucs_do_exemplo_dos_slides():
    grafo = {"S": {"A": 1, "B": 5, "C": 15}, "A": {"G": 10}, "B": {"G": 5}, "C": {"G": 5}}
    pesquisa = resolver(grafo, "S", "G", "ucs")
    assert "".join(pesquisa.explorados) == "SABG"
    assert (pesquisa.caminho, pesquisa.custo) == (("S", "B", "G"), 10)


@pytest.mark.parametrize("algoritmo", PRIORIDADES)
def test_sem_caminho_acaba_e_diz_que_nao_ha_solucao(algoritmo):
    ciclo = {"A": {"B": 1}, "B": {"C": 1}, "C": {"A": 1}, "G": {"A": 1}}
    pesquisa = resolver(ciclo, "A", "G", algoritmo)
    assert pesquisa.caminho is None
    assert set(pesquisa.explorados) == {"A", "B", "C"}


@pytest.mark.parametrize("algoritmo", PRIORIDADES)
def test_comecar_no_objectivo_custa_zero(algoritmo):
    pesquisa = resolver({}, "A", "A", algoritmo)
    assert (pesquisa.caminho, pesquisa.custo) == (("A",), 0)


# Mapa da Roménia dos slides, com as distâncias em linha recta até Bucareste.
ROMENIA = nos_dois_sentidos(
    [
        ("Arad", "Zerind", 75), ("Arad", "Sibiu", 140), ("Arad", "Timisoara", 118),
        ("Zerind", "Oradea", 71), ("Oradea", "Sibiu", 151), ("Timisoara", "Lugoj", 111),
        ("Lugoj", "Mehadia", 70), ("Mehadia", "Drobeta", 75), ("Drobeta", "Craiova", 120),
        ("Sibiu", "Fagaras", 99), ("Sibiu", "Rimnicu", 80), ("Rimnicu", "Craiova", 146),
        ("Rimnicu", "Pitesti", 97), ("Craiova", "Pitesti", 138), ("Fagaras", "Bucareste", 211),
        ("Pitesti", "Bucareste", 101),
    ]
)  # fmt: skip
LINHA_RECTA = {
    "Arad": 366, "Zerind": 374, "Sibiu": 253, "Timisoara": 329, "Oradea": 380, "Lugoj": 244,
    "Mehadia": 241, "Drobeta": 242, "Craiova": 160, "Fagaras": 178, "Rimnicu": 193,
    "Pitesti": 98, "Bucareste": 0,
}  # fmt: skip


@pytest.mark.parametrize(
    ("algoritmo", "custo", "explorados"),
    [
        ("gulosa", 450, "Arad Sibiu Fagaras Bucareste"),
        ("a_estrela", 418, "Arad Sibiu Rimnicu Pitesti Fagaras Bucareste"),
    ],
)
def test_arad_bucareste_como_nos_slides(algoritmo, custo, explorados):
    pesquisa = resolver(ROMENIA, "Arad", "Bucareste", algoritmo, heuristica=LINHA_RECTA.get)
    assert pesquisa.custo == custo
    assert pesquisa.explorados == tuple(explorados.split())


def test_heuristica_nao_consistente_engana_o_a_estrela():
    """Contra-exemplo dos slides: ``h`` é admissível, mas isso não chega em grafo."""
    grafo = {"A": {"B": 1, "C": 3}, "B": {"C": 1}, "C": {"G": 6}}
    h = {"A": 8, "B": 7, "C": 0, "G": 0}
    pesquisa = resolver(grafo, "A", "G", "a_estrela", heuristica=h.get)
    assert (pesquisa.caminho, pesquisa.custo) == (("A", "C", "G"), 9)
    assert resolver(grafo, "A", "G", "ucs").custo == 8


def _mapa_aleatorio(acaso):
    """Grelha com muros; entrar numa casa custa entre 1 e 10."""
    lado = acaso.randint(4, 14)
    custos = {
        (x, y): acaso.choice((1, 1, 2, 5, 10))
        for x in range(lado)
        for y in range(lado)
        if acaso.random() > 0.3
    }
    return {
        (x, y): {
            v: custos[v] for v in ((x + 1, y), (x - 1, y), (x, y - 1), (x, y + 1)) if v in custos
        }
        for x, y in custos
    }


def test_500_mapas_aleatorios_dao_o_custo_do_networkx():
    acaso = random.Random(3)
    sem_solucao = 0
    for _ in range(500):
        grafo = _mapa_aleatorio(acaso)
        inicio, fim = acaso.sample(sorted(grafo), 2)
        arbitro = networkx.DiGraph()
        arbitro.add_nodes_from(grafo)
        arbitro.add_weighted_edges_from((a, b, c) for a in grafo for b, c in grafo[a].items())
        try:
            certo = networkx.dijkstra_path_length(arbitro, inicio, fim)
        except networkx.NetworkXNoPath:
            certo = None
            sem_solucao += 1

        def h(casa, fim=fim):
            return abs(casa[0] - fim[0]) + abs(casa[1] - fim[1])

        resultados = {a: resolver(grafo, inicio, fim, a, heuristica=h) for a in PRIORIDADES}
        if certo is None:
            assert all(r.caminho is None for r in resultados.values())
            continue
        assert resultados["ucs"].custo == resultados["a_estrela"].custo == certo
        assert len(resultados["a_estrela"].explorados) <= len(resultados["ucs"].explorados)
        for r in resultados.values():  # mesmo os que não são óptimos dão um caminho válido
            passos = zip(r.caminho, r.caminho[1:], strict=False)
            assert sum(grafo[a][b] for a, b in passos) == r.custo >= certo
        sem_peso = resolver(grafo, inicio, fim, "a_estrela", heuristica=h, peso=0)
        assert sem_peso == resultados["ucs"]
    assert 50 < sem_solucao < 450  # os dois casos ficam bem testados
