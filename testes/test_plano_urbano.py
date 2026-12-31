"""O CSP do jogo contra juízes que não usam o nosso resolvedor."""

import random
from dataclasses import replace
from itertools import product

import pytest

from ecocity.agentes.aleatorio import Aleatorio
from ecocity.csp.plano_urbano import (
    AGUA,
    ESPACO,
    LIGACAO,
    ORCAMENTO,
    POLUICAO,
    SERVICO,
    montar,
    orcamento_previsto,
    propor,
)
from ecocity.csp.resolvedor import resolver
from ecocity.nucleo.accoes import Construir, aplicar_accao, planear_obra
from ecocity.nucleo.estado import Cidade
from ecocity.nucleo.partida import jogar
from ecocity.nucleo.regras import Regras
from ecocity.nucleo.simulacao import receita
from scripts.arbitro_csp import erros, resolver_com_ortools
from testes.fabrica import INICIAL, REGRAS
from testes.fabrica import montar as montar_cidade
from testes.test_resolvedor import COMBINACOES

HABITACAO = [("habitacao", (6, 5))]


def cidades_ao_acaso(semente, quantas):
    """Momentos de partidas ao acaso, com um saldo e um plano sorteados."""
    acaso = random.Random(semente)
    for i in range(quantas):
        presidentes = (Aleatorio(f"{semente}-{i}-a"), Aleatorio(f"{semente}-{i}-b"))
        estado = acaso.choice([e for e in jogar(REGRAS, presidentes) if not e.resultado])
        cidades = tuple(replace(c, saldo=acaso.randint(150, 800)) for c in estado.cidades)
        tipos = acaso.choices(list(REGRAS.edificios), k=acaso.randint(1, 4))
        yield replace(estado, cidades=cidades), acaso.randrange(2), tipos


@pytest.mark.parametrize("semente", range(4))
def test_encontra_solucao_so_quando_o_ortools_encontra(semente):
    com_solucao, quantas = 0, 40
    for estado, jogador, tipos in cidades_ao_acaso(semente, quantas):
        proposta, juiz = (
            propor(estado, jogador, tipos),
            resolver_com_ortools(estado, jogador, tipos),
        )
        assert not proposta.resposta.desistiu
        assert (proposta.casas is None) == (juiz is None), (jogador, tipos)
        if juiz:
            assert erros(estado, jogador, tipos, list(proposta.casas)) == []
            assert erros(estado, jogador, tipos, juiz) == []
            com_solucao += 1
    assert 0.2 * quantas < com_solucao < 0.9 * quantas


@pytest.mark.parametrize("ajudas", COMBINACOES)
def test_as_ajudas_nunca_mudam_se_ha_solucao(ajudas):
    for estado, jogador, tipos in cidades_ao_acaso(9, 25):
        problema = montar(estado, jogador, tipos).problema
        resposta = resolver(problema, **ajudas, max_nos=20_000)
        if not resposta.desistiu:
            assert bool(resposta.solucao) == bool(propor(estado, jogador, tipos).casas)


def test_o_plano_constroi_se_mesmo_por_ordem_e_pelo_preco_previsto():
    """Cada rua nova muda o mapa. O plano tem de continuar possível até ao fim."""
    for estado, jogador, tipos in cidades_ao_acaso(20, 60):
        rico = replace(estado, cidades=(Cidade(9999), Cidade(9999)))
        proposta, gasto = propor(rico, jogador, tipos), 0
        for tipo, casa in zip(tipos, proposta.casas or (), strict=bool(proposta.casas)):
            rico = replace(rico, jogador=jogador)
            gasto += planear_obra(rico, Construir(tipo, casa)).custo
            rico = aplicar_accao(rico, Construir(tipo, casa))
        if proposta.casas:
            assert gasto <= proposta.plano.custo(proposta.casas)


def test_o_verificador_apanha_cada_erro():
    estado = montar_cidade(HABITACAO)
    for tipo, casa, trecho in (
        ("parque", (6, 5), "não se pode construir"),
        ("parque", (15, 5), "não se pode construir"),
        ("industria", (6, 4), "perto demais"),
        ("escola", (0, 0), "sem habitação"),
        ("eta", (3, 3), "longe do rio"),
    ):
        assert any(trecho in e for e in erros(estado, 0, [tipo], [casa])), tipo
    assert any("por cima" in e for e in erros(estado, 0, ["parque"] * 2, [(6, 3), (6, 3)]))
    assert "falta dinheiro" in erros(
        replace(estado, cidades=(Cidade(9),) * 2), 0, ["eta"], [(7, 3)]
    )


def test_dominios_do_inicio_da_partida():
    """O distrito e as duas margens, menos as ruas que já existem desse lado."""
    plano = montar(INICIAL, 0, ["parque", "eta"])
    livres = 96 + 24 - 5
    assert len(plano.problema.dominios[0]) == len(plano.ruas) == livres
    assert {x for x, _ in plano.problema.dominios[1]} == {7, 8, 11}


def test_a_primeira_solucao_usa_pouca_rua():
    proposta = propor(INICIAL, 0, ["habitacao"] * 4)
    assert proposta.plano.custo(proposta.casas) == 4 * 60


def test_escola_so_entra_no_plano_com_uma_habitacao():
    sozinha = propor(INICIAL, 0, ["escola"])
    assert sozinha.casas is None
    assert sozinha.relaxar == ((SERVICO,),)
    assert propor(INICIAL, 0, ["escola", "habitacao"]).casas
    assert propor(montar_cidade(HABITACAO), 0, ["escola"]).casas


def test_relaxar_diz_todas_as_alternativas():
    pobre = replace(INICIAL, cidades=(Cidade(100),) * 2)
    assert propor(pobre, 0, ["parque_solar"]).relaxar == ((ORCAMENTO,),)
    # Uma só não chega: falta a habitação e falta o dinheiro.
    assert propor(pobre, 0, ["clinica"]).relaxar == ((SERVICO, ORCAMENTO),)


def test_relaxar_a_agua_quando_a_beira_rio_esta_cheia():
    colunas = [(x, y) for x, y in product((7, 8, 11), range(12)) if INICIAL.livre((x, y))]
    cheia = montar_cidade([("parque", c) for c in colunas])
    assert propor(cheia, 0, ["eta"]).relaxar == ((AGUA,),)


def test_motivo_de_cada_casa():
    estado = montar_cidade(HABITACAO)
    proposta = propor(estado, 0, ["industria", "escola", "eta"])
    plano, solucao = proposta.plano, proposta.resposta.solucao
    industria, escola, _ = proposta.casas
    assert plano.porque_nao(0, (9, 0), solucao) == LIGACAO  # rio
    assert plano.porque_nao(0, (6, 4), solucao) == POLUICAO  # ao lado da habitação
    assert plano.porque_nao(1, (0, 0), solucao) == SERVICO
    assert plano.porque_nao(2, (3, 3), solucao) == AGUA
    assert plano.porque_nao(0, escola, solucao) in (ESPACO, POLUICAO)
    assert plano.porque_nao(0, industria, solucao) is None


def test_orcamento_conta_com_a_receita_dos_turnos_de_espera():
    estado = montar_cidade([("clinica", (6, 5))])
    por_turno = receita(estado, 0)
    assert por_turno == -3
    assert orcamento_previsto(estado, 0, 1) == 600
    assert orcamento_previsto(estado, 0, 4) == 600 - 9


def test_casas_preferidas_mantem_o_plano():
    casas = ((2, 2), (4, 9))
    assert propor(INICIAL, 0, ["parque", "parque"], casas).casas == casas


def test_parametros_de_ia_toml_mudam_a_resposta():
    longe = REGRAS.dados["csp"] | {"distancia_poluentes": 30}
    estado = replace(INICIAL, regras=Regras(REGRAS.dados | {"csp": longe}))
    assert propor(INICIAL, 0, ["industria", "habitacao"]).casas
    assert propor(estado, 0, ["industria", "habitacao"]).relaxar == ((POLUICAO,),)


def test_plano_vazio():
    assert propor(INICIAL, 0, []).casas == ()
