"""As partidas de pessoas: só com consentimento, sem adaptação e sem dados pessoais."""

import json
from collections import Counter
from random import Random

import pygame
import pytest

from ecocity.aprendizagem.estudo import Estudo, ler_partidas, tirar_carta
from ecocity.aprendizagem.historico import ENTRADAS, Historico
from ecocity.aprendizagem.modelo import carregar_modelo
from ecocity.aprendizagem.perfil import PerfilDoJogador
from ecocity.interface import inicio, janelas
from ecocity.interface.app import App
from ecocity.interface.cliques import CARTA, CONSENTIMENTO
from ecocity.interface.disposicao import ALTURA, ESTILO, LARGURA
from ecocity.interface.sessao import HUMANO, Sessao
from ecocity.logica.conhecimento import carregar_base
from ecocity.nucleo.accoes import Construir, Demolir, Poupar, aplicar_accao
from testes.fabrica import INICIAL, REGRAS
from testes.test_adaptacao import ate_ao_fim

BASE = carregar_base(REGRAS)


@pytest.fixture
def app(tmp_path):
    pygame.font.init()
    perfil = PerfilDoJogador()
    sessao = Sessao(
        REGRAS, 1, 0, modelo=carregar_modelo(), perfil=perfil, pasta_do_estudo=tmp_path / "p"
    )
    return App(sessao, ms_por_custo=220)


def clicar(app, rect):
    for tipo in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
        app.processar(pygame.event.Event(tipo, pos=rect.center, button=1))


def test_sem_aceitar_nao_comeca_nada(app):
    clicar(app, inicio.BOTOES[(inicio.ESTUDO,)])
    assert app.janela_do_estudo == CONSENTIMENTO
    clicar(app, janelas.BOTOES_CONSENTIMENTO[janelas.RECUSAR])
    assert app.janela_do_estudo is None
    assert app.inicio_aberto and app.sessao.estudo is None


def test_a_partida_do_estudo_do_consentimento_ao_ficheiro(app):
    ecra, sessao = pygame.Surface((LARGURA, ALTURA)), app.sessao
    clicar(app, inicio.BOTOES[(inicio.ESTUDO,)])
    app.desenhar(ecra)
    clicar(app, janelas.BOTOES_CONSENTIMENTO[janelas.ACEITAR])
    assert app.janela_do_estudo == CARTA
    app.desenhar(ecra)
    clicar(app, janelas.BOTOES_CARTA[janelas.COMECAR])
    clicar(app, janelas.BOTOES_AJUDA[janelas.JOGAR])
    clicar(app, ESTILO)
    assert sessao.ver_estilo
    app.desenhar(ecra)

    assert sessao.acompanhamento is None
    assert sessao.adversario == "reactivo"
    assert not sessao.pasta_do_estudo.exists()
    ate_ao_fim(sessao, Random(3))
    app.desenhar(ecra)
    assert sessao.estudo.guardada
    assert sessao.perfil == PerfilDoJogador()  # não conta para o perfil

    (ficheiro,) = sessao.pasta_do_estudo.iterdir()
    dados = json.loads(ficheiro.read_text(encoding="utf-8"))
    assert set(dados) == {"versao", "carta", "entradas", "exemplos", "jogadas"}
    assert dados["carta"] == sessao.estudo.carta
    assert len(dados["jogadas"]) == len(sessao.jogadas)

    # As jogadas chegam para refazer a partida e os números do modelo.
    estado, historico = INICIAL, Historico(HUMANO, BASE)
    for jogador, nome, *resto in dados["jogadas"]:
        assert jogador == estado.jogador
        accao = Poupar()
        if nome == "construir":
            accao = Construir(resto[0], tuple(resto[1:]))
        elif nome == "demolir":
            accao = Demolir(tuple(resto))
        depois = aplicar_accao(estado, accao)
        historico.observar(estado, accao, depois)
        estado = depois
        if jogador == 1 and (guardado := dados["exemplos"].get(str(historico.turnos))):
            assert guardado == pytest.approx(historico.entradas, abs=1e-4)
    assert estado == sessao.estado

    # A partida seguinte já é normal: o consentimento era só para aquela.
    sessao.recomecar()
    assert sessao.estudo is None and sessao.acompanhamento


def test_sair_a_meio_nao_guarda_nada(app):
    app.sessao.estudar(1)
    app.sessao._jogar(Poupar())
    app.sessao.jogar_contra("aleatorio", 1)
    assert not app.sessao.pasta_do_estudo.exists()


def test_as_cartas_saem_em_partes_iguais(tmp_path):
    acaso, cartas = Random(1), Counter()
    for _ in range(12):
        carta = tirar_carta(REGRAS, acaso, tmp_path)
        assert Estudo(carta, BASE, HUMANO).guardar(tmp_path)
        cartas[carta] += 1
    assert cartas == dict.fromkeys(REGRAS["estilos"], 3)


def test_ficheiros_estragados_ou_antigos_ficam_de_fora(tmp_path):
    assert ler_partidas(tmp_path / "nao_existe") == []
    boa = {"versao": 1, "carta": "social", "entradas": list(ENTRADAS), "jogadas": []}
    boa["exemplos"] = {"10": [0.0] * len(ENTRADAS)}
    maus = [{}, [], boa | {"versao": 0}, boa | {"entradas": []}, boa | {"exemplos": {"10": [1]}}]
    for i, dados in enumerate([boa, *maus]):
        (tmp_path / f"{i}.json").write_text(json.dumps(dados), encoding="utf-8")
    (tmp_path / "z.json").write_text("{", encoding="utf-8")
    (partida,) = ler_partidas(tmp_path)
    assert partida.carta == "social" and set(partida.exemplos) == {10}
