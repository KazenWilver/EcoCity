from dataclasses import replace

from ecocity.interface.conversa import POR_PAGINA, Conversa
from ecocity.interface.sessao import CONSELHEIRO, PLANEAR, Sessao
from ecocity.logica.conhecimento import carregar_base
from ecocity.logica.conselheiro import aconselhar
from ecocity.logica.termos import facto
from testes.fabrica import REGRAS, habitada, montar

BASE = carregar_base(REGRAS)
A, B, F = (4, 5), (6, 5), (5, 4)
DOENTE = [("habitacao", A), ("habitacao", B), ("industria", F)]


def parecer(edificios, **campos):
    return aconselhar(habitada(edificios, **campos), 0, BASE)


CLINICA = [c.tipo for c in parecer(DOENTE).conselhos].index("clinica")


def abrir_clinica():
    conversa = Conversa(parecer(DOENTE))
    conversa.abrir_conselho(CLINICA)
    return conversa


def nova_sessao():
    return Sessao(REGRAS, semente=1, atraso_rival_ms=700)


def test_abrir_seguinte_e_recuar():
    conversa = Conversa(parecer(DOENTE))
    assert conversa.porque is None and conversa.casas == set()
    conversa.abrir_conselho(CLINICA)
    assert conversa.casas == {A, F}
    conversa.seguinte()
    assert conversa.casas == {B, F}
    conversa.seguinte()  # dá a volta
    assert conversa.lugar == (1, 2)
    assert conversa.recuar()
    assert not conversa.recuar()


def test_so_se_aprofunda_o_que_foi_deduzido():
    conversa = abrir_clinica()
    conversa.aprofundar(facto("Falta", "clinica", A))
    conversa.aprofundar(conversa.abertos[0][0])
    assert len(conversa.abertos) == 1
    conversa.aprofundar(facto("ArPoluido", A))
    assert conversa.porque.regra == "R1"
    assert conversa.conselho.tipo == "clinica"  # ainda se sabe de onde se partiu


def test_veem_se_todas_as_razoes_de_um_facto():
    """O risco de saúde vem da falta de um parque (R2) e do idoso que lá vive (R6)."""
    conversa = abrir_clinica()
    conversa.aprofundar(facto("RiscoSaude", A))
    assert (conversa.porque.regra, conversa.lugar) == ("R2", (1, 2))
    conversa.seguinte()
    assert (conversa.porque.regra, conversa.lugar) == ("R6", (2, 2))
    conversa.recuar()
    assert conversa.lugar == (1, 2)


def test_o_que_deixa_de_ser_verdade_fecha_se():
    conversa = abrir_clinica()
    conversa.aprofundar(facto("ArPoluido", A))
    conversa.mudar_parecer(parecer(DOENTE, turno=2))
    assert len(conversa.abertos) == 2
    conversa.mudar_parecer(parecer([*DOENTE, ("clinica", (7, 7))]))
    assert conversa.abertos == []


def test_paginas_quando_ha_muitos_conselhos():
    # Quase sem dinheiro, cada edifício urgente dá também o conselho de poupar.
    estado = habitada([*DOENTE, ("central_gasoleo", (8, 0))], rio=40.0)
    pobre = replace(estado.cidades[0], saldo=30)
    muitos = aconselhar(replace(estado, cidades=(pobre, estado.cidades[1])), 0, BASE)
    assert len(muitos.conselhos) > POR_PAGINA
    conversa = Conversa(muitos)
    vistos = []
    for _ in range(conversa.paginas):
        vistos += conversa.visiveis
        conversa.abrir_conselho(len(conversa.visiveis))  # linha vazia: nada
        assert not conversa.abertos
        conversa.seguinte()
    assert tuple(vistos) == muitos.conselhos
    assert conversa.pagina == 0
    conversa.seguinte()
    conversa.mudar_parecer(aconselhar(montar(), 0, BASE))
    assert conversa.pagina == 0


def test_so_um_painel_aberto_de_cada_vez():
    sessao = nova_sessao()
    sessao.escolher(CONSELHEIRO)
    assert sessao.conversa
    sessao.escolher(PLANEAR)
    assert sessao.planeamento and not sessao.conversa
    sessao.alternar_conselheiro()
    assert sessao.conversa and not sessao.planeamento
    sessao.alternar_pesquisa()
    assert sessao.ver_pesquisa and not sessao.conversa
    sessao.alternar_conselheiro()
    assert not sessao.ver_pesquisa
    sessao.alternar_conselheiro()
    assert sessao.conversa is None


def test_seguir_o_conselho_muda_a_conversa():
    sessao = nova_sessao()
    sessao.alternar_conselheiro()
    assert [c.tipo for c in sessao.conversa.parecer.conselhos] == ["habitacao"]
    sessao.escolher("habitacao")
    sessao.clicar_casa(B)
    assert sessao.conversa.parecer is sessao.parecer
    assert "eta" in {c.tipo for c in sessao.parecer.conselhos}


def test_a_conversa_fecha_no_fim_da_partida():
    sessao = nova_sessao()
    sessao.alternar_conselheiro()
    while not sessao.acabou:
        sessao.escolher("poupar")
        sessao.passar_tempo(700)
    assert sessao.conversa is None
    sessao.alternar_conselheiro()
    assert sessao.conversa is None
