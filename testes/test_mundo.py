"""O mundo visual: câmara, imagens, chão, movimento, tamanhos da janela e da cidade."""

import os

import pygame
import pytest

from ecocity.agentes.presidentes import criar
from ecocity.interface import guardada, inicio, mapa, passeio, sprites, tinta
from ecocity.interface.app import App
from ecocity.interface.camara import FOLGA, LADOS, Camara
from ecocity.interface.disposicao import ALTURA, INDICADORES, LARGURA, MENU, MINIMAPA, medidas
from ecocity.interface.livre import JogoLivre
from ecocity.interface.montra import criar_montra
from ecocity.interface.sessao import HUMANO, RIVAL, Sessao
from ecocity.interface.terreno import Terreno, mascara
from ecocity.interface.vida import CHAMINES, Vida
from ecocity.nucleo.accoes import Construir, aplicar_accao
from ecocity.nucleo.estado import estado_inicial
from ecocity.nucleo.mapa import Zona
from testes.fabrica import REGRAS, espelhar, habitada
from testes.test_interface import clicar, comecar, nova_app
from testes.test_partida import ORDEM

JANELAS = ((1280, 720), (1920, 1080), (1366, 768), (2560, 1080), (1024, 768))


@pytest.fixture(autouse=True)
def janela_normal():
    """As medidas dos painéis são partilhadas: cada teste devolve-as como estavam."""
    pygame.font.init()
    yield
    app = nova_app()
    app.redimensionar(pygame.Surface((LARGURA, ALTURA)))


def evento(app, tipo, **dados):
    app.processar(pygame.event.Event(tipo, **dados))


def tecla(app, *teclas):
    for t in teclas:
        evento(app, pygame.KEYDOWN, key=t)
        evento(app, pygame.KEYUP, key=t)


# Câmara


@pytest.mark.parametrize("lado", LADOS)
def test_ir_ao_ecra_e_voltar_da_a_mesma_casa(lado):
    camara = Camara(20, 12)
    camara.lado = lado
    camara.olhar(3.3, 7.9, ja=True)
    for x in range(-3, 23):
        for y in range(-3, 15):
            assert camara.casa(camara.ponto(x + 0.5, y + 0.5)) == (x, y)


def test_aproximar_nao_tira_do_sitio_o_que_esta_debaixo_do_rato():
    camara, rato = Camara(20, 12), (500, 300)
    camara.olhar(10, 6, ja=True)
    antes = camara.mundo(rato)
    while camara.aproximar(1, rato):
        assert camara.mundo(rato) == pytest.approx(antes, abs=0.05)
    assert camara.lado == LADOS[-1]


def test_a_vista_nao_foge_da_cidade():
    camara = Camara(20, 12)
    camara.deslizar(-90_000, 0)
    assert -FOLGA <= camara.foco[0] <= 20 + FOLGA
    assert -FOLGA <= camara.foco[1] <= 12 + FOLGA


# Janela


@pytest.mark.parametrize("tamanho", JANELAS)
def test_em_qualquer_janela_os_paineis_cabem_e_a_cidade_ve_se(tamanho):
    app, ecra = nova_app(), pygame.Surface(tamanho)
    app.redimensionar(ecra)
    logica = pygame.Rect((0, 0), medidas(*tamanho)[1])
    for rect in (INDICADORES, MENU, MINIMAPA, inicio.CAIXA, *inicio.BOTOES.values()):
        assert logica.inflate(2, 2).contains(rect)
    comecar(app)
    app.desenhar(ecra)
    centro = app.disposicao.rect_casa((4, 6)).center
    assert app.livre.collidepoint(centro)
    assert app.disposicao.casa_em(centro) == (4, 6)


def test_construir_com_o_rato_em_ecra_inteiro():
    """O rato dá pontos do ecrã; os painéis pensam noutras medidas."""
    app = nova_app()
    app.redimensionar(pygame.Surface((1920, 1080)))
    clicar(app, tinta.ponto(inicio.BOTOES[inicio.SEPARADOR, "livre"].center))
    clicar(app, tinta.ponto(inicio.BOTOES[(inicio.JOGAR,)].center))
    app.ajuda_aberta = False
    clicar(app, tinta.ponto(app.disposicao.botoes["habitacao"].center))
    evento(app, pygame.MOUSEWHEEL, y=1)
    app.disposicao.camara.olhar(6, 5, ja=True)
    clicar(app, app.disposicao.meio((6, 5)))
    assert app.sessao.estado.edificios[(6, 5)].dono == HUMANO


def test_arrastar_move_a_vista_e_nao_constroi():
    app = nova_app()
    comecar(app)
    app.sessao.escolher("habitacao")
    ponto = app.disposicao.rect_casa((6, 5)).center
    antes = app.disposicao.camara.foco
    evento(app, pygame.MOUSEBUTTONDOWN, pos=ponto, button=1)
    evento(app, pygame.MOUSEMOTION, pos=(ponto[0] + 60, ponto[1] + 10))
    evento(app, pygame.MOUSEBUTTONUP, pos=(ponto[0] + 60, ponto[1] + 10), button=1)
    assert app.disposicao.camara.foco != antes
    assert not app.sessao.jogadas
    novo = app.disposicao.rect_casa((6, 5)).center  # a casa veio atrás do rato
    assert novo == pytest.approx((ponto[0] + 60, ponto[1] + 10), abs=2)


def test_teclas_e_botoes_da_vista():
    app = nova_app()
    comecar(app)
    tecla(app, pygame.K_r)
    do_rival = app.disposicao.camara.foco
    tecla(app, pygame.K_c)
    assert app.disposicao.camara.foco[0] < do_rival[0]
    evento(app, pygame.KEYDOWN, key=pygame.K_d)
    antes = app.disposicao.camara.foco
    app.passar_tempo(100)
    assert app.disposicao.camara.foco[0] > antes[0]
    evento(app, pygame.KEYUP, key=pygame.K_d)
    parada = app.disposicao.camara.foco
    app.passar_tempo(100)
    assert app.disposicao.camara.foco == pytest.approx(parada, abs=0.02)
    tecla(app, pygame.K_TAB)
    assert not app.paineis
    app.desenhar(pygame.Surface((LARGURA, ALTURA)))
    assert not app.disposicao.tapado(INDICADORES.center)
    clicar(app, MINIMAPA.center)
    for _ in range(60):
        app.passar_tempo(30)
    assert app.disposicao.camara.foco == pytest.approx((10, 6), abs=0.5)


def test_mapa_pequeno_vai_e_volta():
    for casa in ((0, 0), (19, 11), (10, 6), (3, 8)):
        ponto = mapa._no_mini(REGRAS.mapa, *casa)
        assert mapa.do_mini(REGRAS.mapa, ponto) == pytest.approx(casa, abs=0.01)


# Imagens


def test_ha_imagem_para_tudo_o_que_o_jogo_desenha():
    nomes = {f"ruas/{i}" for i in range(16)} | {"ruas/ponte"}
    for tipo in REGRAS.edificios:
        for x in range(4):
            for rua_em_baixo in (True, False):
                for margem in (True, False):
                    for melhorado in (True, False):
                        nome = sprites.do_edificio(tipo, (x, 1), rua_em_baixo, margem, melhorado)
                        nomes.add(nome)
    nomes |= {sprites.da_pessoa(p, n) for p in REGRAS.perfis for n in range(40)}
    nomes |= {f"edificios/{nome}" for nome in CHAMINES}
    assert nomes <= set(sprites.indice())
    for nome in sprites.indice():
        assert sprites._original(nome).get_width() > 0


def test_todas_as_melhorias_se_veem():
    for tipo in REGRAS.melhorias:
        antes = sprites._original(sprites.do_edificio(tipo, (1, 1), True))
        depois = sprites._original(sprites.do_edificio(tipo, (1, 1), True, melhorado=True))
        assert pygame.image.tobytes(antes, "RGBA") != pygame.image.tobytes(depois, "RGBA")


def test_so_deita_fumo_quem_polui():
    poluentes = {t.id for t in REGRAS.edificios.values() if t.poluicao > 0}
    assert {nome.rsplit("_", 2)[0] for nome in CHAMINES} <= poluentes


def test_a_rua_liga_se_as_vizinhas():
    assert mascara((5, 5), frozenset({(5, 5)})) == 0
    assert mascara((5, 5), frozenset({(6, 5), (5, 4)})) == 1 + 8


def test_o_dono_ve_se_sem_cor(monkeypatch):
    """A bandeira tem outra forma em cada cidade."""
    monkeypatch.setattr(mapa.tema, "JOGADORES", ((128, 128, 128),) * 2)
    disposicao, telas = nova_app().disposicao, []
    for dono in (HUMANO, RIVAL):
        tela = pygame.Surface((LARGURA, ALTURA))
        mapa._bandeira(tela, disposicao, (5, 5), dono, 64)
        telas.append(pygame.image.tobytes(tela, "RGB"))
    assert telas[0] != telas[1]


def test_clicar_no_telhado_acerta_no_edificio():
    app = nova_app()
    comecar(app)
    app.sessao._mudar(habitada([("escola", (4, 5))]))
    x, y = app.disposicao.rect_casa((4, 5)).center
    telhado = (x, y - round(app.disposicao.lado * 0.36 / tinta.escala()))
    assert app.disposicao.casa_em(telhado) != (4, 5)
    assert app._casa_em(telhado) == (4, 5)
    app.sessao.escolher("escola")  # para construir, conta o chão
    assert app._casa_em(telhado) != (4, 5)


# Chão


def test_o_chao_so_se_repinta_quando_a_cidade_muda(monkeypatch):
    tela, camara = pygame.Surface((900, 600)), Camara(20, 12)
    terreno, pintados = Terreno(REGRAS.mapa), []
    pintar = Terreno._pintar
    monkeypatch.setattr(Terreno, "_pintar", lambda s, *a: pintados.append(a) or pintar(s, *a))
    estado = estado_inicial(REGRAS)
    terreno.desenhar(tela, camara, estado)
    quantos = len(pintados)
    assert quantos
    terreno.desenhar(tela, camara, estado)
    assert len(pintados) == quantos
    novo = aplicar_accao(estado, Construir("habitacao", (6, 5)))
    for _ in range(quantos):  # refaz poucos de cada vez
        terreno.desenhar(tela, camara, novo)
    assert quantos < len(pintados) < 2 * quantos  # só os quadrados onde se construiu


# Movimento


def test_quem_anda_vai_pela_berma_da_direita():
    andar = passeio.ao_longo(((2, 5), (3, 5), (4, 5)), 1.5, 0.4)
    assert (andar.x, andar.y) == pytest.approx((3.5, 5.4))  # de costas para o rio, à direita
    volta = passeio.ao_longo(((4, 5), (3, 5), (2, 5)), 0.5, 0.4)
    assert (volta.x, volta.y) == pytest.approx((3.5, 4.6))
    assert andar.sentido != volta.sentido


def test_carros_so_andam_na_estrada_e_barcos_so_no_rio():
    estado, vida = habitada(ORDEM, espelhar(ORDEM), turno=12), Vida()
    imagens = mapa.imagens(estado)
    for _ in range(400):
        vida.passar_tempo(estado, 40, imagens)
        for carro in vida.carros:
            andar = carro.andar()
            assert (round(andar.x), round(andar.y)) in estado.estradas
        for barco in vida.barcos:
            assert estado.regras.mapa.zona((int(barco.x), int(barco.y))) is Zona.RIO
            y = estado.regras.mapa.linha_ponte
            assert not y - 0.2 < barco.y < y + 1.2  # nunca atravessa a ponte
    assert vida.carros
    assert vida.barcos
    assert len(vida.graos) <= 320


def test_a_vida_nao_mexe_no_jogo():
    """É só enfeite: com ou sem ela, a partida é a mesma."""
    app, estado = nova_app(), habitada(ORDEM, espelhar(ORDEM), turno=12)
    comecar(app)
    app.sessao._mudar(estado)
    for _ in range(50):
        app.vida.passar_tempo(estado, 40, mapa.imagens(estado))
    assert app.sessao.estado is estado


def test_a_montra_joga_sozinha_e_recomeca():
    app = nova_app()
    app.montra = criar_montra(3, 400)
    tela = pygame.Surface((LARGURA, ALTURA))
    for _ in range(45):  # uma partida inteira e o começo de outra
        app.passar_tempo(1300)
    app.desenhar(tela)
    assert app.montra.sessao.semente == 4
    assert not app.sessao.jogadas


# Cidade grande


def test_partida_inteira_na_cidade_grande(tmp_path):
    ficheiro = tmp_path / "partida.json"
    sessao = Sessao(REGRAS, 1, 0, ficheiro_da_partida=ficheiro)
    app = App(sessao, 400)
    sessao.jogar_contra("reactivo", 5, JogoLivre("grande", 30))
    app._entrar_no_jogo()
    assert app.disposicao.mapa.colunas == 30
    pessoa = criar("reactivo", sessao.base, 1)
    for _ in range(16):
        if sessao.vez_do_humano:
            sessao._jogar(pessoa.escolher(sessao.estado))
        else:
            sessao.passar_tempo(1000)
    app.desenhar(pygame.Surface((LARGURA, ALTURA)))
    outra = Sessao(REGRAS, 9, 0, ficheiro_da_partida=ficheiro)
    assert outra.guardada.livre == JogoLivre("grande", 30)
    assert outra.continuar()
    assert outra.estado == sessao.estado
    while not sessao.acabou:
        if sessao.vez_do_humano:
            sessao._jogar(pessoa.escolher(sessao.estado))
        else:
            sessao.passar_tempo(1000)
    assert sessao.regras.turnos == 30
    # Um nível, a seguir, volta ao tamanho de sempre.
    sessao.jogar_nivel("bairro_novo", 1)
    app._entrar_no_jogo()
    assert app.disposicao.mapa == REGRAS.mapa


def test_uma_partida_de_outra_versao_das_regras_nao_se_continua(tmp_path):
    ficheiro = tmp_path / "partida.json"
    sessao = Sessao(REGRAS, 1, 0, ficheiro_da_partida=ficheiro)
    sessao.escolher("poupar")
    texto = ficheiro.read_text(encoding="utf-8")
    assert guardada.ler(ficheiro)
    ficheiro.write_text(texto.replace('"versao": 3', '"versao": 2'), encoding="utf-8")
    assert guardada.ler(ficheiro) is None


def test_as_imagens_vao_no_executavel():
    texto = (sprites.PASTA.parents[2] / "scripts" / "criar_executavel.py").read_text("utf-8")
    assert os.path.exists(sprites.PASTA / "indice.json")
    assert "sprites" in texto
