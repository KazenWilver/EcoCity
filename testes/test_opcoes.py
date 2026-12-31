"""Opções, conselheiro à escolha, jogo livre, estrelas e gráfico do fim."""

import json

import pygame
import pytest

from ecocity.agentes.presidentes import criar
from ecocity.aprendizagem.perfil import PerfilDoJogador, carregar_perfil
from ecocity.interface import balanco, conselheiros, inicio, janelas, livre, movimento, opcoes, tema
from ecocity.interface.app import App
from ecocity.interface.demonstracao import Escolhas
from ecocity.interface.disposicao import ALTURA, LARGURA
from ecocity.interface.guia import PASSOS
from ecocity.interface.livre import JogoLivre
from ecocity.interface.sessao import HUMANO, RIVAL, Sessao
from testes.fabrica import REGRAS


@pytest.fixture(autouse=True)
def ecra():
    pygame.init()
    yield pygame.Surface((LARGURA, ALTURA))
    conselheiros.escolher("willfredy")
    tema.aumentar_letra(False)
    movimento.ligar(False)


def ate_ao_fim(sessao: Sessao, agente: str = "utilidade") -> None:
    pessoa = criar(agente, sessao.base, 1)
    while not sessao.acabou:
        if sessao.vez_do_humano:
            sessao._jogar(pessoa.escolher(sessao.estado))
        else:
            sessao.passar_tempo(9999)


def carregar_em(app: App, rect: pygame.Rect) -> None:
    app.processar(pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=rect.center, button=1))
    app.processar(pygame.event.Event(pygame.MOUSEBUTTONUP, pos=rect.center, button=1))


# Opções


def test_as_opcoes_mudam_com_o_rato_e_ficam_no_perfil(ecra, tmp_path):
    ficheiro = tmp_path / "jogador.json"
    app = App(Sessao(REGRAS, 1, 700, perfil=carregar_perfil(ficheiro)), 400)
    carregar_em(app, inicio.BOTOES[(inicio.OPCOES,)])
    assert app.opcoes_abertas
    for nome in opcoes.TITULOS:
        carregar_em(app, opcoes.BOTOES[nome, -1])
        app.desenhar(ecra)
    lido = carregar_perfil(ficheiro)
    assert lido == app.sessao.perfil
    assert (lido.conselheiro, lido.volume, lido.velocidade) == ("estefania", 75, "calma")
    assert lido.letra_grande and lido.menos_movimento
    assert app.sessao.atraso_rival_ms == opcoes.VELOCIDADES["calma"]
    carregar_em(app, opcoes.BOTOES[(opcoes.FECHAR,)])
    assert not app.opcoes_abertas and app.inicio_aberto


def test_opcoes_estragadas_voltam_ao_normal(tmp_path):
    ficheiro = tmp_path / "jogador.json"
    dados = {"desafio": 0.5, "estrelas": 1, "partidas": 1, "vitorias": 1, "volume": 900}
    dados |= {"conselheiro": 7, "recordes": {"a": [9, 1], "b": [2, 71.5]}}
    ficheiro.write_text(json.dumps(dados), encoding="utf-8")
    lido = carregar_perfil(ficheiro)
    assert (lido.volume, lido.conselheiro) == (100, "willfredy")
    assert lido.recordes == {"b": [2, 71.5]}


def test_o_conselheiro_escolhido_da_o_nome_e_a_imagem(ecra):
    app = App(Sessao(REGRAS, 1, 0), 400)
    assert conselheiros.actual().titulo == "Willfredy, o conselheiro"
    opcoes.mudar(app.sessao.perfil, opcoes.CONSELHEIRO, 1)
    app._aplicar_opcoes()
    figura = conselheiros.actual()
    assert (figura.titulo, figura.a_quem) == ("Estefânia, a conselheira", "à Estefânia")
    app.inicio_aberto = False
    app.sessao.alternar_conselheiro()
    app.desenhar(ecra)


def test_a_letra_grande_so_aumenta_o_texto_pequeno():
    antes = [tema.medir("Energia", t) for t in (13, 28)]
    tema.aumentar_letra(True)
    assert tema.medir("Energia", 13) > antes[0]
    assert tema.medir("Energia", 28) == antes[1]


def test_os_numeros_correm_ate_ao_valor_e_param_com_menos_movimento():
    movimento.ligar(True)
    assert movimento.suave("a", 10) == 10
    assert movimento.suave("a", 20) == 10
    movimento.passar(100)
    assert 10 < movimento.suave("a", 20) < 20
    for _ in range(60):
        movimento.passar(100)
    assert movimento.suave("a", 20) == 20
    movimento.ligar(False)
    assert movimento.suave("a", 90) == 90


# Jogo livre


def test_o_ecra_inicial_escolhe_tudo_do_jogo_livre():
    escolhas = Escolhas(1, tamanhos=tuple(REGRAS["tamanhos"]))
    for nome in (inicio.TAMANHO, inicio.TURNOS, inicio.DIFICULDADE, inicio.TEMPO):
        inicio.marcar(escolhas, (nome, 1))
    assert escolhas.jogo == JogoLivre("grande", 30, "facil", livre.LIMPO)


@pytest.mark.parametrize("turnos", livre.TURNOS)
def test_a_partida_dura_os_turnos_escolhidos(turnos):
    sessao = Sessao(REGRAS, 1, 0)
    sessao.jogar_contra("aleatorio", 3, JogoLivre(turnos=turnos, tempo=livre.VARIAVEL))
    assert sessao.regras.turnos == turnos
    eventos = sessao.estado.eventos
    assert len(eventos) == turnos // livre.TURNOS_POR_EVENTO
    assert all(e.fim <= turnos for e in eventos)


@pytest.mark.parametrize("dificuldade, forca", [i for i in livre.FORCAS.items() if i[1]])
def test_a_dificuldade_fixa_a_forca_do_rival(dificuldade, forca):
    sessao = Sessao(REGRAS, 1, 0)
    sessao.jogar_contra("minimax", 3, JogoLivre(dificuldade=dificuldade))
    for _ in range(4):
        sessao._jogar(sessao.presidentes[RIVAL].decidir(sessao.estado).accao)
        assert sessao.presidentes[RIVAL].forca.id == forca
    assert not sessao.rival_adapta
    sessao.jogar_contra("minimax", 3)
    assert sessao.rival_adapta


# Estrelas, balanço e gráfico


def test_um_nivel_passado_guarda_estrelas_e_o_melhor_ids(ecra):
    app = App(Sessao(REGRAS, 3, 0, perfil=PerfilDoJogador()), 400)
    sessao = app.sessao
    sessao.jogar_nivel("bairro_novo", 3)
    ate_ao_fim(sessao)
    assert sessao.passou and sessao.estrelas[0] and sessao.estrelas[2]
    ganhas, melhor = sessao.perfil.recordes["bairro_novo"]
    assert ganhas == sum(sessao.estrelas)
    assert melhor == round(sessao.resumos[HUMANO].ids, 1)
    app._entrar_no_jogo()
    app.desenhar(ecra)
    # Uma partida pior não estraga o que já se tinha conseguido.
    sessao.perfil.registar("bairro_novo", 1, 10.0)
    assert sessao.perfil.recordes["bairro_novo"] == [ganhas, melhor]


def test_pedir_conselhos_tira_uma_estrela_menos_quando_o_guia_o_pede():
    sessao = Sessao(REGRAS, 3, 0)
    sessao.jogar_nivel("hora_de_ponta", 3)
    sessao.alternar_conselheiro()
    assert sessao.com_ajuda
    sessao.jogar_nivel("bairro_novo", 3)
    assert not sessao.com_ajuda
    sessao.guia.i = next(i for i, p in enumerate(PASSOS) if p.botao == "conselheiro")
    sessao.alternar_conselheiro()
    assert not sessao.com_ajuda


def test_a_historia_e_a_jogada_que_mais_pesou(ecra):
    sessao = Sessao(REGRAS, 3, 0)
    sessao.jogar_contra("utilidade", 3, JogoLivre(turnos=10))
    ate_ao_fim(sessao)
    assert len(sessao.historia) == 11  # o começo e o fim de cada turno
    assert sessao.historia[-1] == tuple(r.ids for r in sessao.resumos)
    melhor = balanco.a_que_mais_pesou(sessao.efeitos, HUMANO)
    assert melhor.ids == max(e.ids for e in sessao.efeitos if e.jogador == HUMANO)
    janelas.fim(ecra, sessao, (0, 0))


def test_o_efeito_diz_o_que_a_jogada_mudou():
    sessao = Sessao(REGRAS, 3, 0)
    ate_ao_fim(sessao)
    assert all(len(e.linhas) <= 3 for e in sessao.efeitos)
    com_luz = next(e for e in sessao.efeitos if e.areas and e.areas[0][0] == "energia")
    assert any("Energia" in texto for texto, _ in com_luz.linhas)
