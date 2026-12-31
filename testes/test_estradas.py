import random
from dataclasses import replace

import pytest

from ecocity.agentes.aleatorio import Aleatorio
from ecocity.nucleo.accoes import Construir, accoes_legais, aplicar_accao, planear_obra
from ecocity.nucleo.estado import Edificio
from ecocity.nucleo.estradas import (
    Terreno,
    casas_novas,
    contar_casas_novas,
    procurar_estrada,
)
from ecocity.nucleo.partida import jogar
from ecocity.nucleo.regras import Regras
from ecocity.pesquisa.caminhos import PRIORIDADES
from testes.fabrica import INICIAL, REGRAS

MAPA = REGRAS.mapa
OPTIMOS = ("ucs", "a_estrela")


def com_pesquisa(estado, algoritmo, peso=1.0):
    pesquisa = {"algoritmo": algoritmo, "peso_heuristica": peso}
    return replace(estado, regras=Regras(estado.regras.dados | {"pesquisa": pesquisa}))


def _ligar(estado, jogador, casa, algoritmo="a_estrela"):
    pesquisa = procurar_estrada(com_pesquisa(estado, algoritmo), jogador, casa)
    return pesquisa.caminho and casas_novas(estado, pesquisa)


def _cidades_aleatorias(quantas):
    """Um momento ao acaso de cada partida, com ruas e edifícios já feitos."""
    acaso = random.Random(5)
    for semente in range(quantas):
        partida = jogar(REGRAS, (Aleatorio(f"{semente}-a"), Aleatorio(f"{semente}-b")))
        yield acaso.choice([e for e in partida if not e.resultado])


def test_ao_lado_da_rua_nao_precisa_de_estrada():
    assert _ligar(INICIAL, 0, (6, 5)) == ()


def test_a_tres_casas_precisa_de_duas_de_estrada():
    assert len(_ligar(INICIAL, 0, (6, 3))) == 2


def test_contorna_os_edificios():
    muro = {(x, 5): Edificio("parque", 0) for x in range(4, 8)}
    estado = replace(INICIAL, edificios=muro)
    # A direito seriam 2 casas; pela margem são 4: (8,5) (8,4) (7,4) e (7,3) ou (6,4).
    assert len(_ligar(estado, 0, (6, 3))) == 4


def test_casa_fechada_nao_tem_caminho():
    muro = {c: Edificio("parque", 0) for c in [(1, 0), (0, 1)]}
    assert _ligar(replace(INICIAL, edificios=muro), 0, (0, 0)) is None


def test_nao_passa_pelo_distrito_do_adversario():
    alcancadas = contar_casas_novas(INICIAL, 0)
    assert all(MAPA.pode_construir(0, c) for c in alcancadas)
    assert len(alcancadas) == 96 + 24 - 5  # tudo menos as ruas dessas zonas


def test_os_dois_lados_tem_estradas_em_espelho():
    for casa in contar_casas_novas(INICIAL, 0):
        if casa[0] < 8:
            espelhado = _ligar(INICIAL, 1, MAPA.espelho(casa))
            assert tuple(MAPA.espelho(c) for c in _ligar(INICIAL, 0, casa)) == espelhado


def test_bfs_nao_ve_custos_e_constroi_mais_do_que_o_a_estrela():
    # Uma rua sobe pela coluna 5. O A* aproveita-a; o BFS só conta passos.
    rua = {(5, y) for y in range(2, 6)}
    estado = replace(INICIAL, estradas=INICIAL.estradas | rua)
    assert len(_ligar(estado, 0, (6, 2), "a_estrela")) == 0
    assert len(_ligar(estado, 0, (6, 2), "bfs")) > 0


def test_heuristica_nunca_exagera_e_e_consistente():
    for estado in _cidades_aleatorias(20):
        terreno = Terreno(estado, 0)
        assert terreno.heuristica(terreno.ponte) == 0
        for casa in contar_casas_novas(estado, 0):
            h = terreno.heuristica(casa)
            assert h <= procurar_estrada(estado, 0, casa, "ucs").custo
            assert all(
                h <= custo + terreno.heuristica(v) for v, custo in terreno.para_a_ponte(casa)
            )


def test_a_estrela_da_o_custo_do_ucs_em_cidades_reais():
    for estado in _cidades_aleatorias(20):
        for casa in contar_casas_novas(estado, 0):
            ucs, a_estrela = (procurar_estrada(estado, 0, casa, a) for a in OPTIMOS)
            assert a_estrela.custo == pytest.approx(ucs.custo)
            assert len(a_estrela.explorados) <= len(ucs.explorados)
            assert len(casas_novas(estado, a_estrela)) == len(casas_novas(estado, ucs))


@pytest.mark.parametrize("algoritmo", PRIORIDADES)
@pytest.mark.parametrize("peso", [1.0, 5.0])
def test_o_destaque_e_a_jogada_concordam_em_todos_os_algoritmos(algoritmo, peso):
    for estado in _cidades_aleatorias(5):
        estado = com_pesquisa(estado, algoritmo, peso)
        for casa, novas in contar_casas_novas(estado, estado.jogador).items():
            pesquisa = procurar_estrada(estado, estado.jogador, casa)
            assert len(casas_novas(estado, pesquisa)) == novas
        for accao in accoes_legais(estado):
            if isinstance(accao, Construir):
                planear_obra(estado, accao)  # não pode ser recusada


def test_mudar_o_peso_muda_os_nos_explorados():
    """Exemplo da secção 8.7 de DECISOES.md: a casa (3, 2) no início da partida."""
    medidas = []
    for w in (0, 1, 2, 5):
        pesquisa = procurar_estrada(com_pesquisa(INICIAL, "a_estrela", w), 0, (3, 2))
        medidas.append((len(pesquisa.explorados), len(casas_novas(INICIAL, pesquisa))))
    assert medidas == [(62, 5), (37, 5), (25, 5), (10, 8)]


def test_o_algoritmo_configurado_decide_a_estrada_do_jogo():
    jogada = Construir("parque", (6, 2))
    saldos = {
        a: aplicar_accao(com_pesquisa(INICIAL, a), jogada).cidades[0].saldo for a in PRIORIDADES
    }
    assert saldos["a_estrela"] == saldos["ucs"] == 600 - 50 - 3 * 5
    assert saldos["dfs"] < saldos["a_estrela"]
