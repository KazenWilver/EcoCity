"""Pausa, passo a passo, velocidade, revisão das decisões e a janela inicial."""

from concurrent.futures import BrokenExecutor, Future, ProcessPoolExecutor
from time import sleep

import pygame
import pytest

from ecocity.interface import comandos, inicio, janelas
from ecocity.interface.app import App
from ecocity.interface.demonstracao import MAX_SEMENTE, Escolhas
from ecocity.interface.disposicao import (
    ALTURA,
    ANTERIOR,
    INICIO,
    LARGURA,
    PESQUISA,
    PORQUE,
    PROXIMA,
)
from ecocity.interface.sessao import Sessao
from ecocity.nucleo.cenario import cenario_sorteado
from ecocity.nucleo.regras import Regras
from testes.fabrica import REGRAS

MUITO = 10_000


@pytest.fixture
def sessao():
    nova = Sessao(REGRAS, semente=1, atraso_rival_ms=700)
    nova.demonstrar(("reactivo", "aleatorio"), semente=5)
    return nova


def test_comeca_no_cenario_da_semente_e_repete_se(sessao):
    assert sessao.estado == cenario_sorteado(REGRAS, 5)
    for _ in range(6):
        sessao.passar_tempo(MUITO)
    primeiras = [j.registo.accao for j in sessao.jogadas]
    sessao.repetir()
    assert not sessao.jogadas
    for _ in range(6):
        sessao.passar_tempo(MUITO)
    assert [j.registo.accao for j in sessao.jogadas] == primeiras


def test_pausa_e_uma_jogada_de_cada_vez(sessao):
    sessao.alternar_pausa()
    sessao.passar_tempo(MUITO)
    assert not sessao.jogadas
    for quantas in (1, 2, 3):
        sessao.uma_jogada()
        for _ in range(3):
            sessao.passar_tempo(MUITO)
        assert len(sessao.jogadas) == quantas
    sessao.alternar_pausa()
    sessao.passar_tempo(MUITO)
    assert len(sessao.jogadas) == 4


def test_a_velocidade_muda_a_espera(sessao):
    esperas = []
    for velocidade in ("lenta", "normal", "rapida"):
        sessao.mudar_velocidade(velocidade)
        sessao.passar_tempo(MUITO)
        quantas, ms = len(sessao.jogadas), 0
        while len(sessao.jogadas) == quantas:
            sessao.passar_tempo(50)
            ms += 50
        esperas.append(ms)
    assert esperas == [3000, 1200, 250]


def test_rever_mostra_a_cidade_que_o_agente_viu(sessao):
    for _ in range(4):
        sessao.passar_tempo(MUITO)
    agora = sessao.estado
    vistas = []
    for _ in range(6):  # mais do que as que há: pára na primeira
        sessao.recuar_decisao()
        vistas.append(sessao.vista)
    assert vistas == [*reversed(sessao.jogadas), sessao.jogadas[0], sessao.jogadas[0]]
    assert sessao.demo.em_pausa
    assert sessao.estado_visto is sessao.jogadas[0].registo.estado
    assert "A rever o turno 1" in sessao.mensagem
    for _ in range(4):
        assert sessao.avancar_decisao()
    assert not sessao.avancar_decisao()
    assert sessao.estado_visto is sessao.estado is agora


def test_porque_abre_a_logica_da_jogada_com_os_nomes_certos(sessao):
    sessao.passar_tempo(MUITO)
    registo = sessao.vista.registo
    sessao.explicar_decisao()
    conversa = sessao.conversa
    assert conversa.conselho.tipo == registo.accao.tipo
    assert sessao.estado_visto is registo.estado
    assert sessao.demo.em_pausa
    frases = " ".join(conversa.parecer.dizer(f) for f in conversa.parecer.saber.conclusoes)
    assert "cidade 1" in frases
    assert "tua" not in frases
    sessao.uma_jogada()
    sessao.passar_tempo(MUITO)
    assert sessao.conversa is None
    sessao.explicar_decisao()  # o Aleatório não usou a lógica
    assert sessao.conversa is None


def test_contra_ti_o_porque_do_rival_nao_se_confunde_com_a_conselheiro():
    sessao = Sessao(REGRAS, semente=1, atraso_rival_ms=0, rival="reactivo")
    sessao.escolher("poupar")
    sessao.passar_tempo(1)
    sessao.explicar_decisao()
    assert sessao.conversa.do_rival
    assert "a cidade do rival" in sessao.conversa.porque.frase
    sessao.alternar_conselheiro()
    assert not sessao.conversa.do_rival
    assert sessao.conversa.parecer.jogador == 0
    sessao.explicar_decisao()
    sessao.escolher("habitacao")  # construir volta ao presente
    assert sessao.conversa is None
    assert sessao.estado_visto is sessao.estado


def test_em_segundo_plano_a_janela_nao_espera_e_joga_igual():
    """Só joga quando o agente acaba de pensar, e a decisão é a mesma."""
    # Sem prazo, para a jogada não depender da rapidez do computador.
    regras = Regras(REGRAS.dados | {"minimax": REGRAS["minimax"] | {"prazo_ms": 10**9}})
    normal = Sessao(regras, 1, atraso_rival_ms=0)
    with ProcessPoolExecutor(1) as executor:
        fundo = Sessao(regras, 1, atraso_rival_ms=0, executor=executor)
        for sessao in (normal, fundo):
            sessao.demonstrar(("minimax", "reactivo"), semente=3)
        for _ in range(3):
            normal.passar_tempo(MUITO)
        for _ in range(2000):
            if len(fundo.jogadas) == 3:
                break
            fundo.passar_tempo(MUITO)
            sleep(0.01)
        assert fundo.estado == normal.estado
        fundo.passar_tempo(1)  # começa a pensar na quarta jogada
        fundo.jogar_contra("minimax", 9)  # e a partida muda antes de ele acabar
        sleep(0.1)
        fundo.passar_tempo(MUITO)
        assert not fundo.jogadas


def test_escolhas_do_inicio():
    escolhas = Escolhas(semente=0)
    escolhas.rodar_agente(0, 1)
    escolhas.rodar_agente(1, -1)
    assert escolhas.agentes == ["aleatorio", "qlearning"]
    escolhas.somar_semente(-1)
    assert escolhas.semente == MAX_SEMENTE
    for algarismo in (1, 2, 3, 4, 0, 5, 7):
        escolhas.escrever_algarismo(algarismo)
    assert escolhas.semente == 234057
    escolhas.apagar_algarismo()
    assert escolhas.semente == 23405


def test_se_o_outro_processo_morrer_o_jogo_continua():
    class Avariado:
        def submit(self, *_):
            futuro = Future()
            futuro.set_exception(BrokenExecutor())
            return futuro

    sessao = Sessao(REGRAS, 1, atraso_rival_ms=0, executor=Avariado())
    sessao.demonstrar(("reactivo", "aleatorio"), semente=3)
    for _ in range(4):
        sessao.passar_tempo(MUITO)
    assert len(sessao.jogadas) == 4


# Com o rato e o teclado


@pytest.fixture(scope="module")
def ecra():
    pygame.font.init()
    return pygame.Surface((LARGURA, ALTURA))


@pytest.fixture
def app():
    nova = App(Sessao(REGRAS, 1, atraso_rival_ms=700), ms_por_custo=220)
    nova.escolhas.agentes = ["reactivo", "aleatorio"]
    nova.escolhas.separador = "demo"
    return nova


def clicar(app, rect):
    for tipo in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
        app.processar(pygame.event.Event(tipo, pos=rect.center, button=1))


def tecla(app, *teclas):
    for t in teclas:
        app.processar(pygame.event.Event(pygame.KEYDOWN, key=t))


def test_demonstracao_inteira_a_partir_da_janela_inicial(app, ecra):
    """Do começo ao fim sem tocar em nada; depois, revê-se a primeira decisão."""
    app.desenhar(ecra)
    app.passar_tempo(MUITO)
    assert not app.sessao.jogadas
    tecla(app, pygame.K_BACKSPACE, pygame.K_4, pygame.K_2)
    clicar(app, inicio.BOTOES[inicio.SEMENTE_DEMO, 1])
    app.desenhar(ecra)
    clicar(app, inicio.BOTOES[(inicio.DEMONSTRAR,)])
    assert app.sessao.semente == 43
    while not app.sessao.acabou:
        app.passar_tempo(MUITO)
        app.desenhar(ecra)
    clicar(app, janelas.BOTOES_FIM[janelas.REVER])
    for _ in app.sessao.jogadas:
        clicar(app, ANTERIOR)
    assert app.sessao.vista is app.sessao.jogadas[0]
    clicar(app, PORQUE)
    assert app.sessao.conversa.do_rival
    app.desenhar(ecra)
    clicar(app, PESQUISA)  # fecha a explicação
    clicar(app, PESQUISA)  # e a lista
    assert app.sessao.conversa is None
    clicar(app, comandos.BOTOES[comandos.REPETIR])
    assert not app.sessao.jogadas
    app.passar_tempo(MUITO)
    assert len(app.sessao.jogadas) == 1


def test_teclas_da_demonstracao(app, ecra):
    clicar(app, inicio.BOTOES[(inicio.DEMONSTRAR,)])
    tecla(app, pygame.K_SPACE)
    assert app.sessao.demo.em_pausa
    for _ in range(3):
        tecla(app, pygame.K_RIGHT)
        app.passar_tempo(16)
    assert len(app.sessao.jogadas) == 3
    tecla(app, pygame.K_LEFT, pygame.K_LEFT)
    assert app.sessao.vista is app.sessao.jogadas[1]
    app.desenhar(ecra)
    tecla(app, pygame.K_RIGHT, pygame.K_RIGHT)  # volta ao presente, sem jogar
    app.passar_tempo(16)
    assert not app.sessao.a_rever
    assert len(app.sessao.jogadas) == 3
    tecla(app, pygame.K_F2, pygame.K_F3, pygame.K_F4)  # são só para quem joga
    assert app.sessao.raio_x_a_vista
    for nome in ("rapida", comandos.PAUSA):
        clicar(app, comandos.BOTOES[nome])
    assert (app.sessao.demo.velocidade, app.sessao.demo.em_pausa) == ("rapida", False)


def test_o_inicio_pausa_e_esc_volta_a_partida(app, ecra):
    tecla(app, pygame.K_ESCAPE)
    assert app.inicio_aberto  # ainda não há partida para onde voltar
    clicar(app, inicio.BOTOES[(inicio.DEMONSTRAR,)])
    app.passar_tempo(MUITO)
    clicar(app, INICIO)
    app.desenhar(ecra)
    app.passar_tempo(MUITO)
    assert len(app.sessao.jogadas) == 1  # a pausa pára o jogo
    clicar(app, janelas.BOTOES_PAUSA[janelas.INICIO])
    app.passar_tempo(MUITO)
    assert len(app.sessao.jogadas) == 1
    clicar(app, inicio.BOTOES[(inicio.AJUDA,)])
    app.desenhar(ecra)
    clicar(app, janelas.BOTOES_AJUDA[janelas.JOGAR])
    assert app.inicio_aberto
    tecla(app, pygame.K_ESCAPE)
    app.passar_tempo(MUITO)
    assert len(app.sessao.jogadas) == 2


def test_escolher_o_rival_e_jogar(app):
    clicar(app, inicio.BOTOES[inicio.SEPARADOR, "livre"])
    while app.escolhas.rival != "reactivo":
        clicar(app, inicio.BOTOES["rival", 1])
    clicar(app, inicio.BOTOES[(inicio.JOGAR,)])
    assert app.ajuda_aberta  # da primeira vez, explica-se como se joga
    clicar(app, janelas.BOTOES_AJUDA[janelas.JOGAR])
    app.sessao.escolher("poupar")
    app.passar_tempo(700)
    assert app.sessao.vista.registo.agente == "reactivo"
    clicar(app, ANTERIOR)
    assert app.sessao.a_rever
    clicar(app, PROXIMA)
    assert not app.sessao.a_rever
    clicar(app, INICIO)
    clicar(app, janelas.BOTOES_PAUSA[janelas.INICIO])
    clicar(app, inicio.BOTOES[(inicio.JOGAR,)])
    assert not app.ajuda_aberta
