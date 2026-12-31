"""Os algoritmos, sem o jogo: exemplos dos slides e comparação com o NetworkX."""

import pytest

from ecocity.pesquisa.caminhos import PRIORIDADES, procurar


def resolver(grafo, inicio, fim, algoritmo, **opcoes):
    """``grafo`` é ``{no: {vizinho: custo}}``."""
    return procurar(
        inicio, lambda no: no == fim, lambda no: grafo.get(no, {}).items(), algoritmo, **opcoes
    )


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
