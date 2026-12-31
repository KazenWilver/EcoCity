"""Os eventos: a agenda, o aviso e o que mudam na cidade."""

from dataclasses import replace

import pytest

from ecocity.agentes.presidentes import criar
from ecocity.logica.conhecimento import carregar_base
from ecocity.logica.conselheiro import aconselhar
from ecocity.nucleo.accoes import Poupar, aplicar_accao
from ecocity.nucleo.balanco import balanco
from ecocity.nucleo.eventos import PRIMEIRO, Evento, anunciados, conhecidos, marcar
from ecocity.nucleo.simulacao import receita, viver_turno
from testes.fabrica import INICIAL, REGRAS, habitada

TIPOS = list(REGRAS.eventos)


@pytest.mark.parametrize("quantos", range(6))
def test_a_agenda_cabe_na_partida_e_nunca_junta_dois(quantos):
    for semente in range(30):
        agenda = marcar(REGRAS, TIPOS, quantos, semente)
        assert len(agenda) == quantos
        assert agenda == marcar(REGRAS, TIPOS, quantos, semente)
        dias = [t for e in agenda for t in range(e.inicio, e.fim + 1)]
        assert len(dias) == len(set(dias))
        assert all(PRIMEIRO <= t <= REGRAS.turnos for t in dias)
        assert all(e.inicio <= e.fim for e in agenda)


def test_os_eventos_da_partida_sao_todos_de_tipos_diferentes():
    assert len({e.tipo for e in marcar(REGRAS, TIPOS, 3, 5)}) == 3


def com(tipo, cidade, turno=5):
    """A mesma cidade, com um evento a decorrer."""
    return replace(habitada(cidade, turno=turno), eventos=(Evento(tipo, turno, turno + 1),))


def test_a_chuva_da_agua_e_tira_sol():
    cidade = [("habitacao", (6, 5)), ("eta", (6, 7)), ("parque_solar", (4, 5))]
    sem, chuva = balanco(habitada(cidade, turno=5), 0), balanco(com("chuva", cidade), 0)
    assert chuva.agua_oferta == pytest.approx(1.2 * sem.agua_oferta)
    assert chuva.energia_oferta == pytest.approx(0.6 * sem.energia_oferta)
    assert viver_turno(com("chuva", cidade)).rio > viver_turno(habitada(cidade, turno=5)).rio - 1


def test_a_neve_so_corta_os_paineis_e_nao_a_central():
    solar, gasoleo = [("parque_solar", (4, 5))], [("central_gasoleo", (4, 5))]
    for cidade, parte in ((solar, 0.3), (gasoleo, 1.0)):
        sem = balanco(habitada(cidade, turno=5), 0).energia_oferta
        assert balanco(com("neve", cidade), 0).energia_oferta == pytest.approx(parte * sem)


def test_um_evento_so_se_conhece_com_um_turno_de_aviso():
    estado = replace(INICIAL, eventos=(Evento("seca", 6, 8),))
    assert [bool(conhecidos(replace(estado, turno=t))) for t in (4, 5, 6)] == [False, True, True]
    assert [bool(anunciados(replace(estado, turno=t))) for t in (4, 5, 6)] == [False, True, False]


def test_a_seca_corta_a_agua_e_fere_o_rio_so_enquanto_dura():
    normal = habitada([("habitacao", (6, 5)), ("eta", (7, 4))], turno=6, rio=80.0)
    seca = replace(normal, eventos=(Evento("seca", 6, 6),))
    assert balanco(seca, 0).agua_oferta == balanco(normal, 0).agua_oferta * 0.5

    def fim_do_dia(estado):
        return aplicar_accao(aplicar_accao(estado, Poupar()), Poupar())

    assert fim_do_dia(seca).rio == fim_do_dia(normal).rio - 3
    # No dia seguinte já acabou.
    amanha = fim_do_dia(seca)
    assert balanco(amanha, 0).agua_oferta == balanco(normal, 0).agua_oferta


def test_a_avaria_corta_a_energia():
    normal = habitada([("parque_solar", (6, 5))], turno=6)
    avaria = replace(normal, eventos=(Evento("avaria", 6, 7),))
    assert balanco(avaria, 0).energia_oferta == pytest.approx(6)


def test_a_festa_rende_por_parque_e_por_comercio():
    normal = habitada([("parque", (6, 5)), ("comercio", (6, 4))], turno=6)
    festa = replace(normal, eventos=(Evento("festa", 6, 7),))
    assert receita(festa, 0) - receita(normal, 0) == 30
    assert receita(festa, 1) == receita(normal, 1)


def test_a_ia_nao_espreita_a_agenda():
    """Um evento que ainda não foi anunciado não pode mudar a jogada."""
    base = carregar_base(REGRAS)
    estado = habitada([("habitacao", (6, 5)), ("comercio", (6, 4))], turno=6, rio=60.0)
    com_segredo = replace(estado, eventos=(Evento("seca", 9, 11),))
    for agente in ("utilidade", "minimax"):
        a, b = (criar(agente, base, 1).decidir(e) for e in (estado, com_segredo))
        assert a.accao == b.accao
        assert a.analise == b.analise


def test_o_conselheiro_avisa_um_turno_antes_e_so_se_nao_houver_sobra():
    base = carregar_base(REGRAS)
    casas = [("habitacao", (x, 5)) for x in (3, 4, 5, 6)]
    justa = habitada([*casas, ("eta", (7, 4)), ("central_gasoleo", (0, 0))], turno=5)
    seca = (Evento("seca", 6, 8),)

    def pede_agua(estado):
        return "eta" in [c.tipo for c in aconselhar(estado, 0, base).a_construir]

    assert not pede_agua(justa)
    assert pede_agua(replace(justa, eventos=seca))
    assert not pede_agua(replace(justa, turno=4, eventos=seca))  # ainda ninguém sabe
    folgada = habitada([("habitacao", (6, 5)), ("eta", (7, 4))], turno=5, eventos=seca)
    assert not pede_agua(folgada)
