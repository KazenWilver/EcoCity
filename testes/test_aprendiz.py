"""O Q-learning na cidade: a situação, a prioridade, a recompensa e a tabela guardada."""

import json
from dataclasses import replace
from itertools import product
from random import Random

import pytest
from gymnasium.utils.env_checker import check_env

from ecocity.agentes.aprendiz import (
    AREAS,
    FICHEIRO,
    PRIORIDADES,
    Aprendiz,
    areas_em_falta,
    carregar_tabela,
    cumprir,
)
from ecocity.aprendizagem.ambiente import CidadeEnv
from ecocity.aprendizagem.qlearning import Tabela, viver
from ecocity.aprendizagem.situacao import QUANTAS, RESPOSTAS, Situacao, resumir
from ecocity.logica.conhecimento import carregar_base
from ecocity.logica.conselheiro import aconselhar
from ecocity.nucleo.accoes import Construir, Melhorar, Poupar, accoes_legais
from ecocity.nucleo.estado import Cidade
from ecocity.nucleo.indicadores import ids
from scripts.treinar_q import AVALIACAO, TREINO
from testes.fabrica import INICIAL, REGRAS, espelhar, habitada, montar

BASE = carregar_base(REGRAS)
LIMITES = REGRAS["qlearning"]
# Uma cidade em que falta quase tudo, para haver várias áreas à escolha.
CARENTE = habitada([("habitacao", (6, 5)), ("habitacao", (6, 7))], turno=4)


def possiveis_em(estado):
    return {AREAS[i] for i in areas_em_falta(aconselhar(estado, 0, BASE))}


def test_ha_216_situacoes_todas_com_numero_diferente():
    todas = product(*(range(len(opcoes)) for opcoes in RESPOSTAS.values()))
    assert sorted(Situacao(r).numero for r in todas) == list(range(216))
    assert QUANTAS == 216


def test_a_situacao_le_a_cidade():
    assert resumir(INICIAL, 0).textos == (
        "muito dinheiro", "energia chega", "água chega", "não polui", "faltam casas", "começo",
    )  # fmt: skip
    # Uma habitação e uma indústria: gastam energia e água, e nada as produz.
    lista = [("habitacao", (6, 5)), ("industria", (2, 5))]
    estado = montar(lista, turno=20, cidades=(Cidade(99), Cidade(600)))
    assert resumir(estado, 0).textos == (
        "pouco dinheiro", "falta energia", "falta água", "polui muito", "faltam casas", "fim",
    )  # fmt: skip
    # O que a outra cidade faz não muda a minha situação.
    assert resumir(estado, 1) == resumir(replace(INICIAL, turno=20), 1)


def test_as_fases_dividem_a_partida():
    fases = [resumir(replace(INICIAL, turno=t), 0).respostas[-1] for t in range(1, 21)]
    assert fases == sorted(fases)
    assert [fases.count(f) for f in (0, 1, 2)] == [7, 7, 6]


def test_as_prioridades_cobrem_todos_os_edificios_uma_vez():
    tipos = [tipo for lista in PRIORIDADES.values() for tipo in lista]
    assert sorted(tipos) == sorted(REGRAS.edificios)


def tipo_da(estado, accao):
    """O edifício que se constrói ou se melhora. ``None`` ao poupar."""
    if isinstance(accao, Melhorar):
        return estado.edificios[accao.casa].tipo
    return getattr(accao, "tipo", None)


def test_cumpre_a_area_com_o_que_a_logica_pede_e_sem_dinheiro_poupa():
    casas = [("habitacao", (6, 5)), ("habitacao", (6, 7))]
    estado = montar(casas, turno=4)
    parecer = aconselhar(estado, 0, BASE)
    for area in AREAS:
        accao = cumprir(estado, area, parecer)
        assert accao in accoes_legais(estado)
        tipo = tipo_da(estado, accao)
        assert tipo is None or tipo in PRIORIDADES[area]
        pedidos = [c.tipo for c in parecer.a_construir if c.tipo in PRIORIDADES[area]]
        if pedidos:
            assert accao == Construir(pedidos[0], accao.casa)
    pobre = replace(estado, cidades=(Cidade(50), Cidade(600)))
    assert cumprir(pobre, "agua", aconselhar(pobre, 0, BASE)) == Poupar()


def test_so_escolhe_areas_em_que_falta_algo():
    """Sem isto, repetia paragens: a situação não diz o que já está construído."""
    parecer = aconselhar(INICIAL, 0, BASE)
    pedidos = {c.tipo for c in parecer.a_construir}
    possiveis = {AREAS[i] for i in areas_em_falta(parecer)}
    assert possiveis == {a for a, tipos in PRIORIDADES.items() if pedidos & set(tipos)}
    assert 0 < len(possiveis) < len(AREAS)
    assert areas_em_falta(replace(parecer, conselhos=())) == list(range(7))


def test_segue_a_melhor_nota_e_a_ficha_diz_qual_foi():
    for area in possiveis_em(CARENTE):
        tabela, notas = Tabela(7), [0.0] * 7
        notas[AREAS.index(area)] = 9.0
        tabela.repor(resumir(CARENTE, 0).numero, notas, [3] * 7)
        registo = Aprendiz(BASE, tabela, 0).decidir(CARENTE)
        assert tipo_da(CARENTE, registo.accao) in PRIORIDADES[area]
        assert registo.prioridade.area == area
        assert registo.prioridade.notas[area] == 9
        assert registo.prioridade.situacao == resumir(CARENTE, 0)
        assert registo.prioridade.conhecida


def test_sem_treino_sorteia_a_area():
    areas = {Aprendiz(BASE, None, s).decidir(CARENTE).prioridade.area for s in range(60)}
    assert areas == possiveis_em(CARENTE)
    assert len(areas) > 2
    assert not Aprendiz(BASE, None, 1).decidir(CARENTE).prioridade.conhecida


# O mundo do treino


def test_o_ambiente_cumpre_a_interface_do_gymnasium():
    check_env(CidadeEnv(REGRAS.estimadas, BASE), skip_render_check=True)


def test_as_recompensas_somam_a_vantagem_final():
    """Sem desastres, a soma das variações é a diferença de IDS no fim."""
    mundo = CidadeEnv(REGRAS, BASE)
    for semente in range(4):
        mundo.reset(seed=semente)
        antes = ids(mundo.estado, mundo.lado) - ids(mundo.estado, 1 - mundo.lado)
        passos = viver(mundo, Tabela(7), Random(semente), 0, semente)
        fim = ids(mundo.estado, mundo.lado) - ids(mundo.estado, 1 - mundo.lado)
        soma = sum(p.recompensa for p in passos)
        castigo = LIMITES["castigo"] if mundo._desastre() else 0
        assert soma == pytest.approx(fim - antes - castigo)
        assert passos[-1].acabou


def test_a_falencia_e_a_morte_do_rio_sao_castigadas():
    """Só quem faliu é castigado; com o rio morto, perde-se sempre."""
    mundo = CidadeEnv(REGRAS, BASE)
    lista = [("industria", (2, 5)), ("central_gasoleo", (2, 7))]
    for jogador, castigado in ((0, True), (1, False)):
        mundo.reset(seed=0)
        mundo.lado = 0
        cidades = [Cidade(600), Cidade(600)]
        cidades[jogador] = Cidade(-500, turnos_negativos=2)
        mundo.estado = montar(turno=5, cidades=tuple(cidades))
        recompensa = mundo.step(AREAS.index("agua"))[1]
        assert mundo.estado.resultado
        assert (recompensa <= -100) == castigado
    mundo.estado = montar(lista, espelhar(lista), turno=5, rio=1.0)
    mundo.lado = 0
    assert mundo.step(AREAS.index("mobilidade"))[1] < -50
    assert mundo.estado.rio == 0


# A tabela guardada


def test_a_tabela_do_jogo_le_se_e_foi_treinada():
    tabela = carregar_tabela(LIMITES)
    assert tabela is not None
    dados = json.loads(FICHEIRO.read_text(encoding="utf-8"))
    assert len(tabela.estados) == len(dados["tabela"]) > 100
    assert sum(sum(tabela.visitas(e)) for e in tabela.estados) == dados["treino"]["passos"]


@pytest.mark.parametrize(
    "estragar",
    [
        lambda d: d.update(versao=0),
        lambda d: d.pop("tabela"),
        lambda d: d["limites"].update(dinheiro=[1, 2]),
        lambda d: d["tabela"].update({"216": d["tabela"][next(iter(d["tabela"]))]}),
        lambda d: d["tabela"][next(iter(d["tabela"]))]["notas"].pop(),
        lambda d: d["tabela"].update({"3": None}),
    ],
)
def test_uma_tabela_estragada_nao_entra(tmp_path, estragar):
    dados = json.loads(FICHEIRO.read_text(encoding="utf-8"))
    estragar(dados)
    ficheiro = tmp_path / "q.json"
    ficheiro.write_text(json.dumps(dados), encoding="utf-8")
    assert carregar_tabela(LIMITES, ficheiro) is None


def test_sem_ficheiro_o_jogo_continua(tmp_path):
    assert carregar_tabela(LIMITES, tmp_path / "nada.json") is None
    accao = Aprendiz(BASE, None, 3).escolher(INICIAL)
    assert isinstance(accao, Construir | Poupar)


def test_treino_avaliacao_e_torneio_nao_partilham_comecos():
    avaliacao = {semente for semente, _ in AVALIACAO}
    treino = range(TREINO, TREINO + LIMITES["partidas"])
    assert not avaliacao & set(treino)
    assert min(avaliacao | {TREINO}) >= 1_000_000  # o torneio começa em 0


def test_as_partidas_da_avaliacao_sao_todas_diferentes():
    """Com o mapa vazio, dois agentes sem acaso repetiam sempre a mesma."""
    mundo, comecos = CidadeEnv(REGRAS, BASE), set()
    for semente, lado in AVALIACAO:
        mundo.reset(seed=semente, options={"lado": lado, "vazio": False})
        assert mundo.lado == lado
        comecos.add((lado, frozenset((c, e.tipo) for c, e in mundo.estado.edificios.items())))
    assert len(comecos) == len(AVALIACAO)
