"""Os níveis vistos por quem joga: guia, pausa, partida guardada, sons, cor e contraste."""

import json
import wave
from dataclasses import replace

import pygame
import pytest

from ecocity.agentes.presidentes import criar
from ecocity.aprendizagem.perfil import PerfilDoJogador
from ecocity.interface import ensaio, guardada, icones, inicio, janelas, som, tema
from ecocity.interface.app import App
from ecocity.interface.disposicao import ALTURA, FECHAR_GUIA, INICIO, LARGURA
from ecocity.interface.guia import PASSOS
from ecocity.interface.sessao import HUMANO, POUPAR, RIVAL, Sessao
from ecocity.nucleo.estado import Resultado
from ecocity.nucleo.eventos import Evento
from ecocity.nucleo.simulacao import FIM_DOS_TURNOS
from testes.fabrica import REGRAS
from testes.test_interface import RAPIDAS, clicar

RAPIDOS = ("bairro_novo", "hora_de_ponta")  # o rival não demora a decidir


@pytest.fixture(scope="module")
def ecra():
    pygame.font.init()
    return pygame.Surface((LARGURA, ALTURA))


@pytest.fixture
def app():
    return App(Sessao(RAPIDAS, 1, atraso_rival_ms=0), ms_por_custo=220)


def tecla(app, *teclas):
    for t in teclas:
        app.processar(pygame.event.Event(pygame.KEYDOWN, key=t))


def comecar_nivel(app, i):
    clicar(app, inicio.BOTOES["nivel", i].center)
    clicar(app, inicio.BOTOES[(inicio.NIVEL,)].center)
    clicar(app, janelas.BOTOES_NIVEL[janelas.COMECAR].center)


def jogar_com(sessao, agente, ate=None):
    """Um agente joga pela pessoa, até ao fim ou durante ``ate`` jogadas."""
    presidente, feitas = criar(agente, sessao.base, 1), 0
    while not sessao.acabou and feitas != ate:
        if sessao.vez_do_humano:
            sessao._jogar(presidente.escolher(sessao.estado))
            feitas += 1
        else:
            sessao.passar_tempo(10_000)


@pytest.mark.parametrize("i", range(6))
def test_cada_nivel_comeca_e_desenha_se(app, ecra, i):
    clicar(app, inicio.BOTOES["nivel", i].center)
    app.desenhar(ecra)
    clicar(app, inicio.BOTOES[(inicio.NIVEL,)].center)
    app.desenhar(ecra)  # a apresentação
    app.passar_tempo(5000)
    assert not app.sessao.jogadas
    clicar(app, janelas.BOTOES_NIVEL[janelas.COMECAR].center)
    nivel = list(app.sessao.niveis.values())[i]
    assert app.sessao.nivel is nivel
    assert app.sessao.regras.turnos == nivel.turnos
    app.sessao.escolher(POUPAR)
    app.passar_tempo(5000)
    app.desenhar(ecra)
    assert app.sessao.vez_do_humano
    assert len(app.sessao.objectivo) == len(nivel.objectivo)


def test_avisa_se_antes_de_criar_o_mundo_do_nivel_5(app, ecra, monkeypatch):
    avisos = []
    monkeypatch.setattr(pygame.display, "flip", lambda: avisos.append(app.sessao.nivel))
    app.ecra = ecra
    comecar_nivel(app, 1)
    assert not avisos  # este começa logo
    clicar(app, INICIO.center)
    clicar(app, janelas.BOTOES_PAUSA[janelas.INICIO].center)
    comecar_nivel(app, 4)
    assert [n.id for n in avisos] == ["hora_de_ponta"]  # o aviso vem antes do mundo
    tecla(app, pygame.K_ESCAPE)
    clicar(app, janelas.BOTOES_PAUSA[janelas.RECOMECAR].center)
    assert len(avisos) == 2


def test_passar_um_nivel_fica_no_perfil_e_leva_ao_seguinte(app, ecra):
    comecar_nivel(app, 0)
    jogar_com(app.sessao, "utilidade")
    assert app.sessao.passou
    assert app.sessao.perfil.niveis == ["bairro_novo"]
    assert "passaste" in app.sessao.desfecho().titulo
    app.desenhar(ecra)
    clicar(app, janelas.BOTOES_FIM_PASSOU[janelas.SEGUINTE].center)
    assert app.sessao.nivel.id == "hora_de_ponta"
    clicar(app, janelas.BOTOES_NIVEL[janelas.COMECAR].center)
    clicar(app, INICIO.center)
    clicar(app, janelas.BOTOES_PAUSA[janelas.INICIO].center)
    assert app.escolhas.nivel == 1  # o primeiro por passar


def test_vencer_sem_cumprir_o_objectivo_nao_passa(app, ecra):
    comecar_nivel(app, 1)
    sessao = app.sessao
    sessao._mudar(replace(sessao.estado, resultado=Resultado(FIM_DOS_TURNOS, HUMANO)))
    assert not sessao.passou
    assert sessao.desfecho().titulo == "Quase!"
    assert sessao.nivel_seguinte is None
    assert janelas.RECOMECAR in janelas.botoes_do_fim(sessao)
    app.desenhar(ecra)


def test_em_equipa_ninguem_se_chama_rival(app, ecra):
    comecar_nivel(app, 5)
    sessao = app.sessao
    sessao.escolher(POUPAR)
    assert sessao.mensagem == "Agora joga o parceiro…"
    app.passar_tempo(5000)
    assert sessao.vista.registo.agente == "parceiro"
    app.desenhar(ecra)
    for vencedor in (HUMANO, RIVAL):
        fim = Resultado(FIM_DOS_TURNOS, vencedor)
        sessao._mudar(replace(sessao.estado, resultado=fim, rio=10.0))
        assert "rival" not in f"{sessao.desfecho()}"


# O guia


def test_o_guia_acompanha_a_cidade_e_acaba_na_kianda(app, ecra):
    comecar_nivel(app, 0)
    sessao, vistos = app.sessao, []
    for tipo in ("habitacao", "parque_solar", "eta", "comercio"):
        vistos.append(sessao.guia.i)
        app.desenhar(ecra)
        assert sessao.guia.passo.botao == tipo
        clicar(app, app.disposicao.botoes[tipo].center)
        app.desenhar(ecra)
        casa = min(sessao.casas_legais[tipo], key=lambda c: (abs(c[0] - 5) + abs(c[1] - 4), c))
        clicar(app, app.disposicao.rect_casa(casa).center)
        app.passar_tempo(5000)
    assert vistos == sorted(set(vistos))
    assert sessao.guia.passo.botao == "kianda"
    clicar(app, app.disposicao.botoes["kianda"].center)
    assert not sessao.guia_a_vista  # a conversa ocupa o lugar
    tecla(app, pygame.K_ESCAPE)
    assert sessao.guia_a_vista
    assert sessao.guia.i == len(PASSOS) - 1
    app.desenhar(ecra)
    clicar(app, FECHAR_GUIA.center)
    assert sessao.raio_x_a_vista


def test_quem_segue_o_guia_e_depois_a_kianda_passa_o_nivel(app):
    comecar_nivel(app, 0)
    sessao = app.sessao
    for tipo in ("habitacao", "parque_solar", "eta", "comercio"):
        sessao.escolher(tipo)
        casa = min(sessao.casas_legais[tipo], key=lambda c: (abs(c[0] - 5) + abs(c[1] - 4), c))
        sessao.clicar_casa(casa)
        sessao.passar_tempo(5000)
    jogar_com(sessao, "reactivo")
    assert sessao.passou, sessao.objectivo


# Pausa


def test_esc_fecha_o_que_esta_aberto_e_so_depois_faz_pausa(app, ecra):
    comecar_nivel(app, 1)
    tecla(app, pygame.K_F4, pygame.K_ESCAPE)
    assert not app.pausa_aberta
    app.sessao.escolher("escola")
    tecla(app, pygame.K_ESCAPE)
    assert not app.pausa_aberta
    tecla(app, pygame.K_ESCAPE)
    assert app.pausa_aberta
    app.desenhar(ecra)
    clicar(app, janelas.BOTOES_PAUSA[janelas.SOM].center)
    assert app.sessao.perfil.som is False
    tecla(app, pygame.K_ESCAPE)
    assert not app.pausa_aberta
    app.sessao.escolher(POUPAR)
    tecla(app, pygame.K_ESCAPE)
    clicar(app, janelas.BOTOES_PAUSA[janelas.RECOMECAR].center)
    assert not app.sessao.jogadas
    assert app.sessao.nivel.id == "hora_de_ponta"


# A partida guardada


def nova_sessao(pasta, perfil=None):
    return Sessao(RAPIDAS, 7, 0, perfil=perfil, ficheiro_da_partida=pasta / "partida.json")


@pytest.mark.parametrize("nivel", [None, "hora_de_ponta", "cidade_equilibrada", "salvar_o_rio"])
def test_continuar_da_a_mesma_cidade(tmp_path, nivel):
    perfil = PerfilDoJogador(desafio=0.8, estilo="social")
    sessao = nova_sessao(tmp_path, perfil)
    if nivel:
        sessao.jogar_nivel(nivel, 5)
    else:
        sessao.jogar_contra("reactivo", 5)
    jogar_com(sessao, "reactivo", ate=7)
    estrelas = perfil.estrelas
    perfil.estilo, perfil.desafio = "ecologista", 0.1  # o que mude depois não conta

    outra = nova_sessao(tmp_path, perfil)
    assert outra.continuar()
    assert outra.estado == sessao.estado
    assert outra.nivel == sessao.nivel
    assert outra.acompanhamento.desafio.valor == sessao.acompanhamento.desafio.valor
    assert perfil.estrelas == estrelas  # as missões não se contam duas vezes
    jogar_com(outra, "reactivo")
    assert perfil.partidas == 1
    assert not (tmp_path / "partida.json").exists()  # acabou: já não há o que continuar
    assert outra.guardada is None


@pytest.mark.parametrize(
    "estraga",
    [
        lambda d: "isto não é JSON",
        lambda d: json.dumps(d | {"versao": 99}),
        lambda d: json.dumps(d | {"nivel": "nivel_que_ja_nao_existe"}),
        lambda d: json.dumps(d | {"jogadas": [["voar", 1, 2]]}),
        lambda d: json.dumps(d | {"jogadas": [["construir", "castelo", 6, 5]]}),
        lambda d: json.dumps(d | {"jogadas": [["construir", "escola", 9, 0]]}),  # no rio
        lambda d: json.dumps({}),
    ],
)
def test_uma_partida_estragada_nao_impede_de_jogar(tmp_path, estraga):
    sessao = nova_sessao(tmp_path)
    sessao.jogar_nivel("bairro_novo", 5)
    jogar_com(sessao, "reactivo", ate=2)
    ficheiro = tmp_path / "partida.json"
    ficheiro.write_text(estraga(json.loads(ficheiro.read_text())), encoding="utf-8")
    outra = nova_sessao(tmp_path)
    assert not outra.continuar()
    assert not outra.jogadas
    assert outra.vez_do_humano


def test_o_estudo_e_a_demonstracao_nao_se_guardam(tmp_path):
    sessao = nova_sessao(tmp_path)
    sessao.demonstrar(("reactivo", "aleatorio"), 1)
    sessao.passar_tempo(10_000)
    sessao.estudar(1)
    sessao.escolher(POUPAR)
    assert guardada.ler(tmp_path / "partida.json") is None


def test_o_botao_continuar_so_serve_com_uma_partida(tmp_path, ecra):
    vazia = App(nova_sessao(tmp_path), 220)
    clicar(vazia, inicio.BOTOES[(inicio.CONTINUAR,)].center)
    assert vazia.inicio_aberto
    sessao = nova_sessao(tmp_path)
    sessao.jogar_nivel("bairro_novo", 5)
    sessao.escolher(POUPAR)
    app = App(nova_sessao(tmp_path), 220)
    app.desenhar(ecra)
    clicar(app, inicio.BOTOES[(inicio.CONTINUAR,)].center)
    assert not app.inicio_aberto
    assert len(app.sessao.jogadas) == 1
    app.desenhar(ecra)


# Eventos


def test_um_evento_anuncia_se_e_depois_diz_ate_quando_dura(app, ecra):
    comecar_nivel(app, 3)
    sessao = app.sessao
    sessao._mudar(replace(sessao.estado, turno=5, eventos=(Evento("seca", 6, 8),)))
    assert sessao.avisos_de_eventos[0].startswith("No próximo turno: Seca")
    app.desenhar(ecra)
    sessao._mudar(replace(sessao.estado, turno=6))
    assert sessao.avisos_de_eventos[0].startswith("Seca, até ao turno 8")
    sessao._mudar(replace(sessao.estado, turno=9))
    assert not sessao.avisos_de_eventos


def test_os_avisos_dos_eventos_cabem_na_faixa(ecra):
    from ecocity.interface.disposicao import EVENTO

    for tipo in REGRAS.eventos.values():
        for texto in (
            f"No próximo turno: {tipo.nome}. {tipo.texto}",
            f"{tipo.nome}, até ao turno 20: {tipo.texto}",
        ):
            assert tema.letra(13, True).size(texto)[0] <= EVENTO.w - 36, texto


# Som


def test_ha_um_ficheiro_para_cada_som_e_sao_curtos():
    for nome in som.NOMES:
        with wave.open(str(som.PASTA / f"{nome}.wav")) as ficheiro:
            segundos = ficheiro.getnframes() / ficheiro.getframerate()
        assert 0.05 <= segundos <= 2.5


def test_a_sessao_so_pede_sons_que_existem(app):
    comecar_nivel(app, 0)
    pedidos = set()
    sessao = app.sessao
    sessao.escolher("demolir")
    presidente = criar("utilidade", sessao.base, 1)
    while not sessao.acabou:
        if sessao.vez_do_humano:
            sessao._jogar(presidente.escolher(sessao.estado))
        else:
            sessao.passar_tempo(10_000)
        pedidos |= set(sessao.sons)
        sessao.sons.clear()
    assert pedidos <= set(som.NOMES)
    assert {"construir", "vitoria"} <= pedidos


def test_sem_som_o_jogo_continua(tmp_path):
    mudo = som.Som(pasta=tmp_path)
    mudo.tocar(["construir"])


# O ensaio do executável


def test_o_ensaio_joga_e_deixa_um_relato(tmp_path, monkeypatch):
    monkeypatch.setattr(ensaio, "FICHEIRO", tmp_path / "ensaio.txt")
    monkeypatch.setattr(ensaio, "NIVEIS", ("bairro_novo",))  # o executável joga os dois
    assert ensaio.ensaiar() == 0
    assert ensaio.FICHEIRO.read_text(encoding="utf-8").endswith("Ensaio completo.\n")


def test_o_ensaio_diz_o_que_falta(tmp_path, monkeypatch):
    monkeypatch.setattr(ensaio, "FICHEIRO", tmp_path / "ensaio.txt")
    monkeypatch.setattr(ensaio, "carregar_modelo", lambda: None)
    assert ensaio.ensaiar() == 1
    assert "Falta o modelo" in ensaio.FICHEIRO.read_text(encoding="utf-8")


# Cor


def luminancia(cor):
    partes = [c / 255 for c in cor]
    r, g, b = [p / 12.92 if p <= 0.03928 else ((p + 0.055) / 1.055) ** 2.4 for p in partes]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contraste(a, b):
    """A fórmula da WCAG 2: de 1 (igual) a 21 (preto e branco)."""
    claro, escuro = sorted((luminancia(a), luminancia(b)), reverse=True)
    return (claro + 0.05) / (escuro + 0.05)


LETRAS = {
    "texto": tema.TEXTO,
    "texto fraco": tema.TEXTO_FRACO,
    "destaque": tema.DESTAQUE,
    "recusa": tema.RECUSA,
    "rio": tema.RIO_TEXTO,
    "cidade 1": tema.JOGADORES[0],
    "cidade 2": tema.JOGADORES[1],
    **{f"Kianda: {grau}": cor for grau, cor in tema.GRAUS.items()},
}


@pytest.mark.parametrize("nome", LETRAS)
def test_as_letras_lem_se_bem(nome):
    for fundo in (tema.FUNDO, tema.PAINEL):
        assert contraste(LETRAS[nome], fundo) >= 4.5


def test_texto_em_botoes_e_etiquetas_le_se_bem():
    assert contraste(tema.TEXTO, tema.PAINEL_CLARO) >= 4.5
    assert contraste(tema.TEXTO_FRACO, tema.PAINEL_CLARO) >= 4.5
    assert contraste(tema.DESTAQUE, tema.PAINEL_CLARO) >= 4.5
    assert contraste(tema.FUNDO, tema.DESTAQUE) >= 4.5
    for cor in tema.RESTRICOES.values():
        assert contraste(tema.TEXTO, cor) >= 3  # letra grande a negrito
    assert contraste((0, 0, 0), (255, 255, 255)) == pytest.approx(21)


def test_o_dono_de_um_edificio_ve_se_a_preto_e_branco():
    """Troca-se a cor das duas cidades pela mesma: os desenhos continuam diferentes."""
    icones.edificio.cache_clear()
    originais = icones.JOGADORES
    try:
        icones.JOGADORES = ((128, 128, 128),) * 2
        meu, dele = (icones.edificio("escola", d, 40) for d in (0, 1))
        a, b = (pygame.image.tobytes(i, "RGBA") for i in (meu, dele))
        assert sum(x != y for x, y in zip(a, b, strict=True)) > 100
    finally:
        icones.JOGADORES = originais
        icones.edificio.cache_clear()


def test_cada_familia_de_restricoes_tem_a_sua_letra():
    assert set(tema.LETRAS_DAS_RESTRICOES) == set(tema.RESTRICOES)
    assert len(set(tema.LETRAS_DAS_RESTRICOES.values())) == len(tema.RESTRICOES)
