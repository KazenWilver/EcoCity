"""Usa a aplicação sem abrir uma janela: eventos falsos e uma imagem em memória."""

import random

import pygame
import pytest

from ecocity.interface import conselheiro, conselheiros, inicio, janelas, mapa, menu
from ecocity.interface.app import App
from ecocity.interface.conversa import Conversa
from ecocity.interface.disposicao import (
    AJUDA,
    ALTURA,
    LARGURA,
    PESQUISA,
    SEGUINTE,
    linha_do_conselho,
    linha_do_plano,
)
from ecocity.interface.sessao import CONSELHEIRO, DEMOLIR, HUMANO, MELHORAR, PLANEAR, POUPAR, Sessao
from ecocity.interface.sprites import icone
from ecocity.nucleo.regras import Regras
from testes.fabrica import REGRAS, espelhar, habitada
from testes.test_partida import ORDEM, _partida


@pytest.fixture(scope="module")
def ecra():
    pygame.font.init()
    return pygame.Surface((LARGURA, ALTURA))


# O Minimax a uma só jogada e com poucas candidatas: aqui prova-se a janela, não a força do rival.
RAPIDAS = Regras(
    REGRAS.dados
    | {
        "minimax": REGRAS["minimax"] | {"profundidade": 1, "max_candidatas": 4},
        "forcas": {i: n | {"profundidade": 1} for i, n in REGRAS["forcas"].items()},
    }
)


def nova_app(semente=1):
    app = App(Sessao(RAPIDAS, semente, atraso_rival_ms=700), ms_por_custo=220)
    app.escolhas.rival = "aleatorio"  # o mais rápido
    return app


def clicar(app, posicao, botao=1):
    for tipo in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
        app.processar(pygame.event.Event(tipo, pos=posicao, button=botao))


def comecar(app):
    clicar(app, inicio.BOTOES[inicio.SEPARADOR, "livre"].center)
    clicar(app, inicio.BOTOES[(inicio.JOGAR,)].center)
    clicar(app, janelas.BOTOES_AJUDA[janelas.JOGAR].center)


def test_construir_com_o_rato(ecra):
    app = nova_app()
    comecar(app)
    clicar(app, app.disposicao.botoes["habitacao"].center)
    clicar(app, app.disposicao.rect_casa((6, 5)).center)
    app.desenhar(ecra)
    assert app.sessao.estado.edificios[(6, 5)].dono == HUMANO


def test_ajuda_tapa_o_jogo_e_pausa_o_rival():
    app = nova_app()
    clicar(app, app.disposicao.botoes[POUPAR].center)
    assert not app.sessao.jogadas
    comecar(app)
    clicar(app, app.disposicao.botoes[POUPAR].center)
    clicar(app, AJUDA.center)
    app.passar_tempo(5000)
    assert len(app.sessao.jogadas) == 1


def test_botao_direito_e_esc_limpam_a_escolha():
    app = nova_app()
    comecar(app)
    botao = app.disposicao.botoes["escola"].center
    clicar(app, botao)
    clicar(app, (400, 300), botao=3)
    assert app.sessao.escolha is None
    clicar(app, botao)
    app.processar(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
    assert app.sessao.escolha is None


def test_ver_a_pesquisa_no_mapa_nao_muda_a_partida(ecra):
    app = nova_app()
    comecar(app)
    antes = app.sessao.estado
    app.processar(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_F2))
    for casa in ((3, 2), (9, 0), (15, 3), (6, 6)):  # livre, rio, do rival e rua
        app.rato = app.disposicao.rect_casa(casa).center
        app.desenhar(ecra)
    assert app.sessao.ver_pesquisa
    clicar(app, PESQUISA.center)
    assert not app.sessao.ver_pesquisa
    assert app.sessao.estado == antes


def test_planear_e_construir_com_o_rato(ecra):
    app = nova_app()
    comecar(app)
    clicar(app, app.disposicao.botoes[PLANEAR].center)
    app.desenhar(ecra)
    for tipo in ("industria", "escola", "habitacao"):
        clicar(app, app.disposicao.botoes[tipo].center)
        app.desenhar(ecra)
    plano = app.sessao.planeamento
    clicar(app, linha_do_plano(0).center)
    assert plano.foco == 0
    for x in range(REGRAS.mapa.colunas):  # todas as explicações se desenham
        app.rato = app.disposicao.rect_casa((x, 5)).center
        app.desenhar(ecra)
    casa = plano.casas[2]
    clicar(app, app.disposicao.rect_casa(casa).center)
    assert app.sessao.estado.edificios[casa].tipo == "habitacao"
    assert plano.tipos == ["industria", "escola"]


def test_plano_sem_solucao_desenha_se(ecra):
    app = nova_app()
    comecar(app)
    app.processar(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_F3))
    for tipo in ("parque_solar", "escola", "clinica", "parque_solar"):
        clicar(app, app.disposicao.botoes[tipo].center)
    app.desenhar(ecra)
    assert app.sessao.planeamento.conselhos()
    app.processar(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
    assert app.sessao.planeamento is None


DOENTE = [("habitacao", (4, 5)), ("habitacao", (6, 5)), ("industria", (5, 4))]


def test_perguntar_porque_o_conselheiro_com_o_rato(ecra):
    app = nova_app()
    comecar(app)
    app.sessao._mudar(habitada(DOENTE))
    antes = app.sessao.estado
    clicar(app, app.disposicao.botoes[CONSELHEIRO].center)
    app.desenhar(ecra)
    conversa = app.sessao.conversa
    clinica = [c.tipo for c in conversa.visiveis].index("clinica")
    clicar(app, linha_do_conselho(clinica).center)
    assert (conversa.conselho.tipo, conversa.lugar) == ("clinica", (1, 2))
    app.desenhar(ecra)
    clicar(app, SEGUINTE.center)
    assert conversa.lugar == (2, 2)
    risco = next(li for li in conselheiro.linhas_do_porque(conversa) if li.regra == "R2")
    clicar(app, risco.rect.center)
    assert conversa.porque.facto.predicado == "RiscoSaude"
    app.desenhar(ecra)
    clicar(app, PESQUISA.center)
    assert conversa.porque.facto.predicado == "Urgente"
    for _ in range(2):  # da explicação para a lista, e da lista para fora
        app.processar(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
    assert app.sessao.conversa is None
    assert app.sessao.estado is antes


def test_todas_as_explicacoes_cabem_no_painel(ecra):
    """Em cidades de partidas ao acaso. Uma explicação grande dobra-se, mas nunca transborda."""
    app, dobradas = nova_app(), 0
    comecar(app)
    for semente in range(6):
        for estado in _partida(semente)[:-1]:
            app.sessao._mudar(estado)
            app.sessao.conversa = conversa = Conversa(app.sessao.parecer)
            for conselho in conversa.parecer.conselhos:
                conversa.abertos = [(conselho.factos[0], 0)]
                linhas = conselheiro.linhas_do_porque(conversa)
                assert linhas[-1].rect.bottom <= SEGUINTE.y
                for linha in linhas:
                    if linha.dobrada:
                        conversa.aprofundar(linha.facto)
                        assert len(conselheiro.linhas_do_porque(conversa)) > 1
                        dobradas += 1
                        break
            app.desenhar(ecra)
    assert dobradas


def test_casas_e_posicoes_correspondem():
    disposicao = nova_app().disposicao
    disposicao.ver_tudo(pygame.Rect(0, 0, LARGURA, ALTURA))
    for x in range(REGRAS.mapa.colunas):
        for y in range(REGRAS.mapa.linhas):
            rect = disposicao.rect_casa((x, y))
            assert disposicao.casa_em(rect.topleft) == (x, y)
            assert disposicao.casa_em((rect.right - 1, rect.bottom - 1)) == (x, y)
    assert disposicao.casa_em((0, 0)) is None


def test_todos_os_botoes_tem_icone_e_explicacao(ecra):
    app = nova_app()
    assert set(app.disposicao.botoes) == {
        *(*REGRAS.edificios, PLANEAR, CONSELHEIRO, MELHORAR, DEMOLIR, POUPAR)
    }
    for escolha in app.disposicao.botoes:
        figura = conselheiros.actual().id if escolha == CONSELHEIRO else escolha
        assert icone(figura, 40).get_size() == (40, 40)
        assert len(menu.dica_edificio(app.sessao, escolha)) > 1


@pytest.mark.parametrize("semente", range(4))
def test_clicar_em_qualquer_sitio_nunca_falha(ecra, semente):
    """Eventos ao acaso, com os botões úteis mais frequentes, durante várias partidas."""
    acaso = random.Random(semente)
    app = nova_app(semente)
    alvos = [
        *(r.center for r in app.disposicao.botoes.values()),
        inicio.BOTOES[inicio.SEPARADOR, "livre"].center,
        inicio.BOTOES[(inicio.JOGAR,)].center,
        *(r.center for r in (*janelas.BOTOES_AJUDA.values(), janelas.BOTOES_FIM["recomecar"])),
    ]
    fins = 0
    for i in range(4000):
        if acaso.random() < 0.4:
            posicao = acaso.choice(alvos)
        else:
            posicao = (acaso.randrange(-50, LARGURA + 50), acaso.randrange(-50, ALTURA + 50))
        sorte = acaso.random()
        if sorte < 0.75:
            clicar(app, posicao, acaso.choice((1, 1, 1, 1, 1, 2, 3, 4, 5)))
        elif sorte < 0.95:
            app.processar(pygame.event.Event(pygame.MOUSEMOTION, pos=posicao))
        else:
            nomes = (
                "K_F1",
                "K_F2",
                "K_F3",
                "K_F4",
                "K_F5",
                "K_ESCAPE",
                "K_a",
                "K_TAB",
                "K_c",
                "K_t",
            )
            tecla = getattr(pygame, acaso.choice(nomes))
            app.processar(pygame.event.Event(pygame.KEYDOWN, key=tecla))
        acabou_antes = app.sessao.acabou
        app.passar_tempo(acaso.randrange(0, 900))
        acabou_agora = app.sessao.acabou and not acabou_antes
        fins += acabou_agora
        if i % 20 == 0 or acabou_agora:
            app.desenhar(ecra)
    assert fins >= 1


@pytest.fixture
def cidade_cheia():
    app = nova_app()
    comecar(app)
    app.sessao._mudar(habitada(ORDEM, espelhar(ORDEM), turno=20))
    return app


def test_cidadaos_andam_so_entre_a_habitacao_e_o_destino_escolhido(cidade_cheia):
    app, vistos = cidade_cheia, set()
    for _ in range(600):
        app.passeio.passar_tempo(50)
        for quem, andar in app.passeio.posicoes().items():
            caminho = app.sessao.escolhas()[quem].destino.caminho
            assert (round(andar.x), round(andar.y)) in caminho
            vistos.add(quem)
    assert vistos == {q for q, o in app.sessao.escolhas().items() if o.destino}


def test_clicar_num_cidadao_abre_a_ficha(ecra, cidade_cheia):
    app = cidade_cheia
    app.passeio.passar_tempo(16)
    app.passeio.passar_tempo(1200)
    andar = next(iter(app.passeio.posicoes().values()))
    ponto = mapa.ponto_da_figura(app.disposicao, andar)
    clicar(app, ponto)
    assert app.sessao.seguido == mapa.cidadao_em(app.disposicao, app.passeio, ponto)
    app.rato = ponto
    app.desenhar(ecra)
    app.processar(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
    assert app.sessao.seguido is None


def test_todas_as_fichas_se_desenham(ecra, cidade_cheia):
    for quem in cidade_cheia.sessao.escolhas():
        cidade_cheia.sessao.seguir(quem)
        cidade_cheia.desenhar(ecra)


def test_se_o_destino_desaparece_a_volta_recomeca(cidade_cheia):
    app = cidade_cheia
    app.passeio.passar_tempo(16)
    vazia = habitada([("habitacao", (4, 5))])
    app.sessao._mudar(vazia)
    app.passeio.passar_tempo(16)
    assert app.passeio.posicoes() == {}
