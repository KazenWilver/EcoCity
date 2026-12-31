"""Hora do dia, tempo, casas vivas, mapas de calor e movimento."""

from dataclasses import replace

import pygame
import pytest

from ecocity.agentes.cidadao import bairros
from ecocity.interface import ambiente, calor, movimento
from ecocity.interface.app import App
from ecocity.interface.disposicao import ALTURA, LARGURA, linha_do_indicador
from ecocity.interface.sessao import Sessao
from ecocity.nucleo.estado import estado_inicial
from ecocity.nucleo.eventos import Evento
from ecocity.nucleo.indicadores import indicadores
from testes.fabrica import REGRAS, espelhar, habitada
from testes.test_partida import ORDEM

CIDADE = habitada(ORDEM[:17], espelhar(ORDEM[:9]), turno=3)


@pytest.fixture
def app():
    pygame.init()
    app = App(Sessao(REGRAS, 1, 0), 400)
    app.inicio_aberto = False
    app.sessao._mudar(CIDADE)
    app._limpar()
    movimento.ligar(True)
    yield app
    movimento.ligar(False)


@pytest.fixture
def ecra():
    return pygame.Surface((LARGURA, ALTURA))


def no_turno(turno: int, evento: str | None = None):
    eventos = (Evento(evento, turno, turno + 1),) if evento else ()
    return replace(CIDADE, turno=turno, eventos=eventos)


def test_dez_turnos_sao_um_dia_e_a_noite_e_curta():
    horas = [ambiente.hora_do(replace(estado_inicial(REGRAS), turno=t)) for t in range(1, 21)]
    assert horas[10] - horas[0] == pytest.approx(1)
    noites = [ambiente.escuridao(h) for h in horas]
    assert noites[0] == noites[1] == 0
    assert max(noites) == 1
    assert sum(n > 0.5 for n in noites) <= 10


def test_a_luz_muda_devagar_e_nunca_anda_para_tras():
    luz = ambiente.Ambiente()
    luz.mudar(no_turno(3))
    antes = luz.hora
    luz.mudar(no_turno(6))
    assert luz.hora == antes
    luz.passar_tempo(300)
    assert antes < luz.hora < ambiente.hora_do(no_turno(6))
    luz.mudar(no_turno(1))  # partida nova
    assert luz.hora == ambiente.hora_do(no_turno(1))


@pytest.mark.parametrize("evento", REGRAS.eventos)
@pytest.mark.parametrize("menos", [False, True])
def test_cada_evento_se_ve(app, ecra, evento, menos):
    movimento.ligar(True, menos)
    app.desenhar(ecra)
    for turno in (3, 8):  # de dia e de noite
        app.sessao._mudar(no_turno(turno, evento))
        app._limpar()
        app.passar_tempo(400)
        assert app.vida.ambiente.tempo == {evento: 1.0}
        app.desenhar(ecra)
        com = pygame.image.tobytes(ecra, "RGB")
        app.sessao._mudar(no_turno(turno))
        app._limpar()
        app.passar_tempo(400)
        app.desenhar(ecra)
        assert com != pygame.image.tobytes(ecra, "RGB")


def test_o_animo_e_a_satisfacao_de_quem_la_vive():
    animo = calor.animo(CIDADE)
    assert animo.keys() == {c.habitacao for j in (0, 1) for c in CIDADE.cidades[j].moradores}
    pessoas = bairros(CIDADE, 0)
    total = sum(d.escolhida.utilidade for d in pessoas.decisoes)
    assert sum(animo[c.habitacao] for c in pessoas.moradores) == pytest.approx(total)


def test_os_mapas_de_calor_usam_os_numeros_dos_indicadores():
    notas = indicadores(CIDADE, 0)
    ar = calor.valores(CIDADE, calor.AR)
    casas = bairros(CIDADE, 0).lugares
    assert 100 * sum(ar[c] for c in casas) / len(casas) == pytest.approx(notas.espacos_verdes)
    agua = calor.valores(CIDADE, calor.AGUA)
    assert all(100 * agua[c] == pytest.approx(notas.agua) for c, _ in CIDADE.do_jogador(0))
    trajectos = calor.valores(CIDADE, calor.TRANSPORTES)
    media = [trajectos[c.habitacao] for c in CIDADE.cidades[0].moradores]
    assert 100 * sum(media) / len(media) == pytest.approx(notas.transportes)
    for qual in calor.MAPAS:
        assert all(0 <= v <= 1 for v in calor.valores(CIDADE, qual).values())


def test_a_tecla_m_e_o_indicador_abrem_o_mapa_de_calor(app, ecra):
    sessao = app.sessao
    for qual in (*calor.MAPAS, None):
        app.processar(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_m))
        assert sessao.mapa_de_calor == qual
        app.desenhar(ecra)
    agua = linha_do_indicador(2).center
    app.processar(pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=agua, button=1))
    assert sessao.mapa_de_calor == calor.AGUA
    app.processar(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
    assert sessao.mapa_de_calor is None and not app.pausa_aberta


def test_a_jogada_faz_subir_o_que_mudou(app, ecra):
    casa = min(app.sessao.casas_legais["eta"])
    app.sessao.escolher("eta")
    app.sessao.clicar_casa(casa)
    app.passar_tempo(16)
    (texto,) = [t for t in app.vida.textos if t.casa == casa]
    assert any("Água" in frase and bom for frase, bom in texto.linhas)
    app.desenhar(ecra)
    app.pausa_aberta = False
    for _ in range(200):
        app.vida.passar_tempo(app.sessao.estado, 16, {})
    assert not app.vida.textos


def test_abrir_uma_janela_passa_devagar_da_imagem_anterior(app, ecra):
    app.passar_tempo(16)
    app.desenhar(ecra)
    antes = ecra.get_at((LARGURA // 2, ALTURA // 2))
    app.pausa_aberta = True
    app.desenhar(ecra)
    assert app._transicao == 0
    assert ecra.get_at((LARGURA // 2, ALTURA // 2)) == antes
    for _ in range(30):
        app.passar_tempo(16)
        app.desenhar(ecra)
    assert app._anterior is None
    assert ecra.get_at((LARGURA // 2, ALTURA // 2)) != antes
