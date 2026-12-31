"""O Raio-X diz o que o agente fez, e tudo o que diz cabe no painel."""

from itertools import product

import pygame
import pytest

from ecocity.agentes.aprendiz import PRIORIDADES
from ecocity.agentes.presidentes import AGENTES
from ecocity.agentes.registo import Prioridade, RegistoDecisao
from ecocity.aprendizagem.situacao import RESPOSTAS, Situacao
from ecocity.interface import raio_x, tema
from ecocity.interface.disposicao import (
    ALTURA,
    ANTERIOR,
    LARGURA,
    PORQUE,
    PROXIMA,
    RAIO_X,
    linha_da_candidata,
)
from ecocity.interface.sessao import Sessao
from ecocity.nucleo.accoes import Construir, Demolir, Melhorar, Poupar, aplicar_accao
from ecocity.nucleo.regras import Regras
from testes.fabrica import INICIAL, REGRAS

RAPIDAS = Regras(REGRAS.dados | {"minimax": REGRAS["minimax"] | {"profundidade": 2}})


@pytest.fixture(scope="module", autouse=True)
def letras():
    pygame.font.init()


def ver_tudo(agentes, semente, regras=RAPIDAS):
    """Uma demonstração inteira, sem ninguém tocar em nada."""
    sessao = Sessao(regras, semente, atraso_rival_ms=700)
    sessao.demonstrar(agentes, semente)
    while not sessao.acabou:
        antes = len(sessao.jogadas)
        sessao.passar_tempo(10_000)
        assert len(sessao.jogadas) == antes + 1
    return sessao


@pytest.fixture(scope="module")
def partidas():
    pares = [("minimax", "utilidade"), ("reactivo", "aleatorio"), ("qlearning", "reactivo")]
    return [ver_tudo(par, semente) for par in pares for semente in (1, 2)]


def test_demonstracao_completa_e_o_raio_x_coincide_com_o_jogado(partidas):
    for sessao in partidas:
        assert len(sessao.decisoes) == len(sessao.jogadas) == 2 * sessao.estado.turno
        assert sessao.estado.turno == REGRAS.turnos or "aleatorio" in sessao.demo.agentes  # faliu
        seguintes = [j.registo.estado for j in sessao.jogadas[1:]] + [sessao.estado]
        for jogada, depois in zip(sessao.jogadas, seguintes, strict=True):
            registo = jogada.registo
            assert aplicar_accao(registo.estado, registo.accao) == depois
            assert registo.agente == sessao.demo.agentes[jogada.jogador]
            assert getattr(registo.accao, "casa", None) == jogada.casa
            if registo.analise:
                assert registo.analise.melhor.jogada == registo.accao
                assert registo.analise.melhor.exacto


def test_os_agentes_que_nao_usam_uma_tecnica_dizem_no(partidas):
    reactivo, aleatorio = partidas[2].jogadas[0].registo, partidas[2].jogadas[1].registo
    assert "Sorteou uma de" in raio_x.problema(aleatorio)[1]
    assert "Regra" in raio_x.problema(reactivo)[1]
    assert "Não fez plano" in raio_x.sitios(reactivo)[0]
    assert reactivo.analise is aleatorio.analise is aleatorio.parecer is None


def test_a_estrada_do_raio_x_e_a_que_foi_construida(partidas):
    for sessao in partidas:
        for jogada in sessao.jogadas:
            registo = jogada.registo
            if not isinstance(registo.accao, Construir):
                assert "não precisa" in raio_x.estrada(registo)
                continue
            depois = aplicar_accao(registo.estado, registo.accao)
            novas = len(depois.estradas) - len(registo.estado.estradas)
            assert novas == len(registo.obra.estrada)
            assert (f"{novas} casa" in raio_x.estrada(registo)) == (novas > 0)


def _largura(texto, tamanho=13, negrito=False):
    return tema.letra(tamanho, negrito).size(texto)[0]


def test_tudo_cabe_no_painel(partidas):
    livre = raio_x.LARGURA_TEXTO
    for sessao in partidas:
        for jogada in sessao.jogadas:
            registo = jogada.registo
            facto, regra = raio_x.problema(registo)
            assert _largura(facto) <= livre
            assert _largura(regra) <= PORQUE.x - RAIO_X.x - 84
            assert max(map(_largura, raio_x.sitios(registo))) <= livre
            assert _largura(raio_x.estrada(registo)) <= livre
            if registo.analise:
                assert _largura(raio_x.trabalho(registo)) <= RAIO_X.w - 28
            if registo.prioridade:
                assert max(map(_largura, raio_x.situacao(registo))) <= livre
                assert len(raio_x.sitios(registo)) == 1  # a situação começa na linha seguinte
                assert _largura(raio_x.experiencia(registo)) <= RAIO_X.w - 28


def test_todas_as_situacoes_e_a_maior_experiencia_cabem():
    situacoes = [Situacao(r) for r in product(*(range(len(o)) for o in RESPOSTAS.values()))]
    notas, muitas = dict.fromkeys(raio_x.AREAS, 0.0), dict.fromkeys(raio_x.AREAS, 99_999)
    for situacao, vistas in product(situacoes, (muitas, dict.fromkeys(raio_x.AREAS, 0))):
        prioridade = Prioridade("mobilidade", situacao, notas, vistas, ("mobilidade",))
        registo = RegistoDecisao("qlearning", INICIAL, Poupar(), prioridade=prioridade)
        assert max(map(_largura, raio_x.situacao(registo))) <= raio_x.LARGURA_TEXTO
        assert _largura(raio_x.experiencia(registo)) <= RAIO_X.w - 28


def test_o_q_learning_mostra_a_area_que_escolheu(partidas):
    for sessao in partidas[4:]:
        for jogada in (j for j in sessao.jogadas if j.jogador == 0):
            prioridade, accao = jogada.registo.prioridade, jogada.registo.accao
            assert prioridade.area in prioridade.possiveis
            melhor = max(prioridade.notas[a] for a in prioridade.possiveis)
            assert prioridade.notas[prioridade.area] == melhor
            if isinstance(accao, Construir):
                assert accao.tipo in PRIORIDADES[prioridade.area]
            elif isinstance(accao, Melhorar):
                tipo = jogada.registo.estado.edificios[accao.casa].tipo
                assert tipo in PRIORIDADES[prioridade.area]
            else:
                assert "agora não podia" in raio_x.problema(jogada.registo)[1]


def test_o_nome_de_qualquer_jogada_cabe_na_tabela(partidas):
    registo = next(j.registo for j in partidas[0].jogadas if j.registo.estado.edificios)
    accoes = [Construir(tipo, (14, 10)) for tipo in REGRAS.edificios] + [Demolir((14, 10))]
    for accao in [*accoes, Poupar()]:
        texto = raio_x.abreviar(registo, accao)
        # Entre o começo da linha e o valor mais largo, à direita da coluna.
        assert 14 + _largura(texto, negrito=True) <= 232 - _largura("até −99,9")
        assert 246 + _largura(texto) <= RAIO_X.w


def test_todas_as_decisoes_se_desenham(partidas):
    ecra = pygame.Surface((LARGURA, ALTURA))
    for sessao in partidas:
        for i in range(len(sessao.decisoes)):
            sessao.revista = i
            for rato in ((-1, -1), linha_da_candidata(1).center, PORQUE.center):
                raio_x.desenhar(ecra, sessao, rato)
        sessao.revista = None


def test_o_rato_numa_candidata_diz_a_casa(partidas):
    sessao = partidas[0]
    sessao.revista = 0
    avaliadas = sessao.vista.registo.analise.avaliadas
    for i in range(raio_x.MAX_CANDIDATAS):
        casa = getattr(avaliadas[i].jogada, "casa", None)
        assert raio_x.casa_em(sessao, linha_da_candidata(i).center) == casa
    assert raio_x.casa_em(sessao, ANTERIOR.center) is None
    sessao.revista = None


def test_os_botoes_do_raio_x_nao_se_tapam():
    rects = [ANTERIOR, PROXIMA, PORQUE, *map(linha_da_candidata, range(5))]
    for i, rect in enumerate(rects):
        assert RAIO_X.contains(rect)
        assert rect.collidelist(rects[i + 1 :]) == -1


def test_todos_os_agentes_tem_nome():
    assert set(AGENTES) == {"aleatorio", "reactivo", "utilidade", "qlearning", "minimax"}
    assert list(raio_x.AREAS) == list(PRIORIDADES)
