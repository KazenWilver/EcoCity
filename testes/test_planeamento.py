"""O botão "Onde construir?" visto pela sessão, sem janela."""

from dataclasses import replace

import pytest

from ecocity.interface.sessao import DEMOLIR, HUMANO, PLANEAR, POUPAR, Sessao
from ecocity.nucleo.regras import Regras
from ecocity.nucleo.simulacao import receita
from testes.fabrica import REGRAS, habitada, montar
from testes.test_sessao import ATRASO


@pytest.fixture
def sessao():
    sessao = Sessao(REGRAS, semente=1, atraso_rival_ms=ATRASO)
    sessao.escolher(PLANEAR)
    return sessao


def planear(sessao, *tipos):
    for tipo in tipos:
        sessao.escolher(tipo)
    return sessao.planeamento


def test_planear_nao_muda_a_partida(sessao):
    antes = sessao.estado
    assert len(planear(sessao, "habitacao", "escola").casas) == 2
    assert sessao.estado is antes
    assert sessao.escolha is None


def test_construir_a_partir_do_plano_mantem_os_outros_no_sitio(sessao):
    plano = planear(sessao, "habitacao", "escola", "industria")
    habitacao, escola, industria = plano.casas
    sessao.clicar_casa(habitacao)
    assert sessao.estado.edificios[habitacao].tipo == "habitacao"
    assert plano.tipos == ["escola", "industria"]
    assert plano.casas == (escola, industria)


def test_o_plano_refaz_se_depois_da_jogada_do_rival(sessao):
    plano = planear(sessao, "eta")
    sessao.escolher(POUPAR)
    sessao.passar_tempo(ATRASO)
    assert sessao.planeamento is plano
    assert plano.estado is sessao.estado


def test_maximo_de_edificios(sessao):
    plano = planear(sessao, *["parque"] * 5)
    assert len(plano.tipos) == REGRAS["csp"]["max_edificios"] == 4
    assert "já tem 4" in sessao.mensagem
    assert not sessao.disponivel("parque")
    sessao.recuar_plano()
    assert len(plano.tipos) == 3
    assert sessao.disponivel("parque")


def test_recuar_ate_fechar(sessao):
    planear(sessao, "parque")
    sessao.recuar_plano()
    assert sessao.planeamento.tipos == []
    sessao.recuar_plano()
    assert sessao.planeamento is None


def test_casa_riscada_explica_o_motivo_e_nao_constroi(sessao):
    sessao._mudar(montar([("habitacao", (6, 5))]))
    planear(sessao, "industria")
    sessao.clicar_casa((6, 4))
    assert "Indústria: a menos de 3 casas de habitação ou escola" in sessao.mensagem
    sessao.clicar_casa((9, 0))
    assert "não se pode construir" in sessao.mensagem
    assert not sessao.jogadas


def test_sem_solucao_aconselha(sessao):
    plano = planear(sessao, "escola")
    assert "Não cabem todos" in sessao.mensagem
    assert plano.conselhos() == ["aceitar um serviço longe das habitações"]
    planear(sessao, "habitacao")
    assert plano.casas
    assert not plano.conselhos()


def test_se_o_dinheiro_ainda_nao_chega_o_plano_fica_a_espera(sessao):
    """O plano conta com a receita dos turnos de espera; hoje pode não chegar."""
    vizinhos = [("habitacao", c) for c in ((6, 5), (5, 5), (5, 7), (6, 7))]
    estado = habitada([*vizinhos, ("industria", (1, 6))], turno=15)
    assert receita(estado, HUMANO) > 60
    pobre = replace(estado.cidades[HUMANO], saldo=70)
    sessao._mudar(replace(estado, cidades=(pobre, estado.cidades[1])))
    plano = planear(sessao, "paragem", "comercio")
    sessao.clicar_casa(plano.casas[1])
    assert "só tens 70" in sessao.mensagem
    assert sessao.planeamento is plano
    assert plano.tipos == ["paragem", "comercio"]


def test_abrir_outra_coisa_fecha_o_plano(sessao):
    sessao._mudar(habitada([("habitacao", (6, 5))]))
    planear(sessao, "parque")
    sessao.escolher(DEMOLIR)
    assert sessao.planeamento is None
    assert sessao.escolha == DEMOLIR
    sessao.escolher(PLANEAR)
    assert sessao.escolha is None
    sessao.alternar_pesquisa()
    assert sessao.planeamento is None


def test_contagem_dos_motivos_bate_certo_com_o_dominio(sessao):
    sessao._mudar(montar([("habitacao", (6, 5))]))
    plano = planear(sessao, "industria")
    csp = plano.proposta.plano
    riscadas = sum(n for _, n in plano.contar_motivos())
    assert riscadas + len(csp.problema.dominios[0]) == len(csp.ruas)


@pytest.mark.parametrize(
    ("distancia", "ajudas", "nos"), [(3, True, 3), (12, True, 5), (12, False, 684)]
)
def test_demonstracao_da_defesa(distancia, ajudas, nos):
    """DECISOES.md, secção 10.11: os nós que o painel mostra em cada passo."""
    ligadas = dict.fromkeys(("mrv", "forward_checking", "ac3"), ajudas)
    csp = REGRAS.dados["csp"] | {"distancia_poluentes": distancia} | ligadas
    sessao = Sessao(Regras(REGRAS.dados | {"csp": csp}), semente=1, atraso_rival_ms=ATRASO)
    sessao.escolher(PLANEAR)
    plano = planear(sessao, "industria", "escola", "habitacao")
    assert plano.casas
    assert plano.proposta.resposta.nos == nos
    plano.focar(0)
    assert "poluicao" in plano.motivos.values()
