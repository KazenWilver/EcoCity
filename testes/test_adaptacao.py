"""O jogo ajusta-se à pessoa: desafio, forças, missões, perfil e a previsão do rival."""

import json
from dataclasses import replace
from random import Random

import pygame
import pytest

from ecocity.agentes.candidatas import imaginar
from ecocity.agentes.estilos import FAMILIAS
from ecocity.agentes.presidentes import criar
from ecocity.aprendizagem import missoes
from ecocity.aprendizagem.acompanhamento import Acompanhamento
from ecocity.aprendizagem.desafio import Desafio, Forca, ler_forcas
from ecocity.aprendizagem.historico import ENTRADAS
from ecocity.aprendizagem.modelo import EstiloPrevisto, Sinal, carregar_modelo
from ecocity.aprendizagem.perfil import PerfilDoJogador, carregar_perfil
from ecocity.interface import estilo, raio_x, tema
from ecocity.interface.disposicao import INDICADORES as PAINEL
from ecocity.interface.disposicao import PESQUISA, RAIO_X
from ecocity.interface.sessao import HUMANO, RIVAL, Sessao
from ecocity.logica.conhecimento import carregar_base
from ecocity.nucleo.accoes import Poupar, accoes_legais, aplicar_accao
from ecocity.nucleo.cenario import cenario_sorteado
from ecocity.nucleo.regras import INDICADORES
from testes.fabrica import INICIAL, REGRAS

BASE = carregar_base(REGRAS)
MODELO = carregar_modelo()
CALMO, NORMAL, FORTE = ler_forcas(REGRAS)


def previsao(estilo, confianca=0.8):
    outros = [e for e in REGRAS["estilos"] if e != estilo]
    return EstiloPrevisto(
        {estilo: confianca} | dict.fromkeys(outros, (1 - confianca) / len(outros)), 5
    )


def notas(**mudadas):
    return dict.fromkeys(INDICADORES, 60.0) | mudadas


# Desafio


def levar(desafio, valor, acima):
    """Turnos seguidos acima ou abaixo do normal, até D chegar ao valor."""
    for _ in range(40):
        if desafio.valor == valor:
            return
        desafio.observar(1, desafio.normal(1) + (10 if acima else -10))
    raise AssertionError(f"D nunca chegou a {valor}")


def test_o_exemplo_da_histerese():
    """O de DECISOES.md, 13.8: sobe a 0,70, e a 0,65 continua Forte."""
    desafio = Desafio(REGRAS)
    assert (desafio.valor, desafio.forca) == (0.5, NORMAL)
    levar(desafio, 0.65, acima=True)
    assert desafio.forca == NORMAL
    levar(desafio, 0.70, acima=True)
    assert desafio.forca == FORTE
    for valor in (0.65, 0.55):
        levar(desafio, valor, acima=False)
        assert desafio.forca == FORTE
    levar(desafio, 0.50, acima=False)
    assert desafio.forca == NORMAL
    levar(desafio, 0.25, acima=False)
    assert desafio.forca == NORMAL
    levar(desafio, 0.20, acima=False)
    assert desafio.forca == CALMO
    levar(desafio, 0.35, acima=True)
    assert desafio.forca == CALMO


def test_perto_do_limite_o_nivel_nao_salta():
    """A oscilar à volta de 0,70, um só limite mudava em todos os turnos."""
    desafio, forcas = Desafio(REGRAS), []
    levar(desafio, 0.70, acima=True)
    for i in range(20):
        desafio.observar(1, desafio.normal(1) + (10 if i % 2 else -10))
        forcas.append((desafio.forca, desafio.valor >= FORTE.sobe))
    assert {forca for forca, _ in forcas} == {FORTE}
    assert len({acima for _, acima in forcas}) == 2


def test_dentro_da_margem_o_desafio_nao_muda_e_nunca_sai_de_0_a_1():
    desafio = Desafio(REGRAS)
    for diferenca in (5, -5, 0):
        desafio.observar(3, desafio.normal(3) + diferenca)
        assert (desafio.valor, desafio.mudanca) == (0.5, 0)
    for ids, fim in ((100, 1), (0, 0)):
        for turno in range(1, 41):
            desafio.observar(turno, ids)
            assert 0 <= desafio.valor <= 1
        assert desafio.valor == fim


def test_o_desafio_continua_onde_ficou():
    assert Desafio(REGRAS, 0.9).forca == FORTE
    assert Desafio(REGRAS, 0.0).forca == CALMO


# Níveis do rival


def test_com_folga_so_sorteia_jogadas_perto_da_melhor():
    escolhidas = set()
    for semente in range(8):
        estado = cenario_sorteado(REGRAS, semente // 4)
        rival = criar("minimax", BASE, semente)
        rival.forca = CALMO
        registo = rival.decidir(estado)
        jogada = next(a for a in registo.analise.avaliadas if a.jogada == registo.accao)
        assert jogada.exacto
        assert jogada.valor >= registo.analise.melhor.valor - CALMO.folga
        assert registo.accao in accoes_legais(estado)
        assert registo.forca == CALMO
        assert registo.analise.profundidade <= CALMO.profundidade
        escolhidas.add((semente // 4, registo.accao))
    assert len(escolhidas) > 2  # mais do que uma por cidade


def test_a_folga_da_o_valor_exacto_de_todas_as_que_cabem_nela():
    estado = cenario_sorteado(REGRAS, 4)
    rival = criar("minimax", BASE, 0)
    rival.forca = Forca("x", "X", profundidade=2, folga=10)
    com = rival.decidir(estado).analise
    certa = criar("minimax", BASE, 0)
    certa.forca = Forca("x", "X", profundidade=2, folga=100)
    verdade = {a.jogada: a.valor for a in certa.decidir(estado).analise.avaliadas}
    perto = {j for j, v in verdade.items() if v > com.melhor.valor - 10}
    assert perto <= {a.jogada for a in com.avaliadas if a.exacto}
    assert all(verdade[a.jogada] == a.valor for a in com.avaliadas if a.exacto)


def test_o_nivel_forte_joga_como_o_minimax_sem_niveis():
    estado = cenario_sorteado(REGRAS, 2)
    livre, forte = criar("minimax", BASE, 0), criar("minimax", BASE, 0)
    forte.forca = FORTE
    assert livre.decidir(estado).analise == forte.decidir(estado).analise


# Previsão


def jogar(pessoa, semente, rival="reactivo", perfil=None, modelo=MODELO):
    """Uma partida acompanhada, com o mapa vazio, como contra uma pessoa.

    Por cada jogada do rival: o que ele decidiu, a missão e a previsão que ficaram.
    """
    presidentes = pessoa, criar(rival, BASE, semente, modelo=modelo)
    segue = Acompanhamento(REGRAS, BASE, HUMANO, modelo, perfil)
    estado, vistos = INICIAL, []
    while estado.resultado is None:
        registo = presidentes[estado.jogador].decidir(estado)
        depois = aplicar_accao(estado, registo.accao)
        for quem in (segue, *presidentes):
            quem.observar(estado, registo.accao, depois)
        if estado.jogador == RIVAL:
            vistos.append((registo, segue.missao, segue.previsto))
        estado = depois
    return segue, vistos


def test_os_edificios_do_estilo_entram_nas_jogadas_imaginadas():
    favoritos = REGRAS["estilos"]["industrialista"]["favoritos"]
    estado = cenario_sorteado(REGRAS, 1)
    imaginadas = imaginar(estado, BASE, favoritos)
    pagaveis = {t for t in favoritos if REGRAS.edificios[t].custo <= estado.cidades[0].saldo}
    assert pagaveis <= {getattr(j, "tipo", None) for j in imaginadas}
    assert set(imaginadas) <= set(accoes_legais(estado))
    assert len(imaginadas) <= REGRAS["minimax"]["max_candidatas"]
    sem = imaginar(replace(estado), BASE)
    assert not pagaveis <= {getattr(j, "tipo", None) for j in sem}


def test_o_rival_so_usa_o_estilo_quando_tem_confianca():
    pessoa = FAMILIAS["gosto"]("industrialista", BASE, "x")
    _, vistos = jogar(pessoa, 3, "utilidade")  # o utilidade não prevê ninguém
    assert all(registo.estilo is None for registo, *_ in vistos)

    rival, estado = criar("minimax", BASE, 0, modelo=MODELO), cenario_sorteado(REGRAS, 3)
    rival.forca, usos = Forca("x", "X", profundidade=1, folga=0), []
    while estado.resultado is None:
        agente = rival if estado.jogador else pessoa
        registo = agente.decidir(estado)
        depois = aplicar_accao(estado, registo.accao)
        rival.observar(estado, registo.accao, depois)
        if estado.jogador:
            usos.append(registo)
        estado = depois
    assert all(r.estilo is None for r in usos[: MODELO.primeiro_turno])
    assert all(r.estilo for r in usos[MODELO.primeiro_turno :])
    for r in usos:
        favoritos = r.estilo and REGRAS["estilos"][r.estilo.estilo]["favoritos"]
        assert r.estilo_usado == bool(favoritos and r.estilo.confianca >= 0.5)
    assert any(r.estilo_usado for r in usos)


# Missões


def test_a_missao_aponta_a_area_descurada_mais_baixa():
    notas_ = notas(agua=50.0, espacos_verdes=40.0, habitacao=10.0)
    missao = missoes.escolher(REGRAS, notas_, 5, 0.5, previsao("industrialista"))
    assert (missao.area, missao.alvo, missao.prazo) == ("espacos_verdes", 60, 10)
    assert missao.estilo == "industrialista"
    assert missoes.escolher(REGRAS, notas_, 5, 0.5, previsao("social")).area == "habitacao"


@pytest.mark.parametrize(
    "previsto", [None, previsao("industrialista", 0.4), previsao("equilibrado")]
)
def test_sem_certeza_a_missao_e_a_area_mais_fraca(previsto):
    missao = missoes.escolher(REGRAS, notas(transportes=20.0), 5, 0.5, previsto)
    assert (missao.area, missao.estilo) == ("transportes", None)


def test_mais_desafio_pede_mais_e_o_alvo_tem_tecto():
    alvos = [missoes.escolher(REGRAS, notas(agua=30.0), 5, d, None).alvo for d in (0, 0.5, 1)]
    assert alvos == [40, 50, 60]
    altas = dict.fromkeys(INDICADORES, 85.0)
    assert missoes.escolher(REGRAS, altas, 5, 1, None).alvo == 95
    assert missoes.escolher(REGRAS, dict.fromkeys(INDICADORES, 86.0), 5, 1, None) is None


def test_so_ha_missoes_com_tempo_para_as_cumprir():
    dadas = [t for t in range(1, 21) if missoes.escolher(REGRAS, notas(), t, 0.5, None)]
    assert dadas == list(range(5, 16))


def test_missoes_durante_a_partida():
    segue, vistos = jogar(criar("utilidade", BASE, 1), 1)
    assert [m is None for _, m, _ in vistos[:4]] == [True] * 4
    assert vistos[4][1] is not None
    assert segue.acabadas and segue.missao is None
    assert segue.perfil.estrelas == segue.estrelas == sum(c for _, c in segue.acabadas)


def test_um_fraco_e_um_forte_recebem_desafio_e_missoes_diferentes():
    forte, _ = jogar(criar("utilidade", BASE, 1), 1)
    assert forte.desafio.forca == FORTE
    valores = []
    for semente, gosto in enumerate(("industrialista", "ecologista", "social")):
        pessoa = FAMILIAS["gosto"](gosto, BASE, f"fraco-{semente}")
        pessoa.ruido = 1.0  # joga ao calhas entre as jogadas de que gosta
        fraco, _ = jogar(pessoa, semente)
        assert fraco.desafio.valor < forte.desafio.valor
        valores.append(fraco.desafio.forca)
    assert CALMO in valores


def test_sem_modelo_ha_desafio_e_missoes_mas_nao_ha_estilo():
    segue, vistos = jogar(criar("reactivo", BASE, 1), 1, modelo=None)
    assert all(previsto is None for *_, previsto in vistos)
    assert segue.acabadas
    assert all(m.estilo is None for m, _ in segue.acabadas)
    assert segue.desafio.valor != REGRAS["desafio"]["inicio"]


# Perfil


def test_o_perfil_fica_guardado_e_o_desafio_continua(tmp_path):
    ficheiro = tmp_path / "perfis" / "jogador.json"
    perfil = carregar_perfil(ficheiro)
    assert perfil == PerfilDoJogador()
    segue, _ = jogar(criar("utilidade", BASE, 1), 1, perfil=perfil)
    lido = carregar_perfil(ficheiro)
    assert lido == perfil
    assert (lido.partidas, lido.desafio) == (1, segue.desafio.valor)
    assert set(json.loads(ficheiro.read_text(encoding="utf-8"))) == {
        "desafio", "estrelas", "partidas", "vitorias", "niveis", "estilo", "som",
        "volume", "conselheiro", "velocidade", "letra_grande", "menos_movimento", "recordes",
    }  # fmt: skip
    assert Acompanhamento(REGRAS, BASE, HUMANO, None, lido).desafio.valor == lido.desafio


@pytest.mark.parametrize(
    "texto",
    ["{", "[]", "{}", '{"desafio": 7, "estrelas": 0, "partidas": 0, "vitorias": 0}',
     '{"desafio": 0.5, "estrelas": -1, "partidas": 0, "vitorias": 0}'],
)  # fmt: skip
def test_um_perfil_estragado_comeca_de_novo(tmp_path, texto):
    ficheiro = tmp_path / "jogador.json"
    ficheiro.write_text(texto, encoding="utf-8")
    assert carregar_perfil(ficheiro) == PerfilDoJogador()


def test_um_perfil_antigo_continua_a_servir(tmp_path):
    ficheiro = tmp_path / "jogador.json"
    antigo = '{"desafio": 0.5, "estrelas": 3, "partidas": 2, "vitorias": 1}'
    ficheiro.write_text(antigo, encoding="utf-8")
    assert carregar_perfil(ficheiro) == PerfilDoJogador(0.5, 3, 2, 1)


def test_se_nao_conseguir_guardar_o_jogo_continua(tmp_path):
    ocupado = tmp_path / "perfis"
    ocupado.write_text("não é uma pasta", encoding="utf-8")
    assert not PerfilDoJogador(ficheiro=ocupado / "jogador.json").guardar()


# Na sessão


def ate_ao_fim(sessao, acaso):
    while not sessao.acabou:
        if sessao.vez_do_humano:
            legais = [a for a in accoes_legais(sessao.estado) if not isinstance(a, Poupar)]
            sessao._jogar(acaso.choice(legais or [Poupar()]))
        else:
            sessao.passar_tempo(10_000)


def test_na_sessao_o_rival_segue_o_nivel_do_desafio():
    sessao = Sessao(REGRAS, 1, 0, modelo=MODELO, perfil=PerfilDoJogador(desafio=0.0))
    sessao.jogar_contra("minimax", 1)
    assert sessao.presidentes[RIVAL].forca == CALMO
    ate_ao_fim(sessao, Random(1))
    assert {j.registo.forca for j in sessao.decisoes} == {CALMO}
    assert sessao.perfil.partidas == 1
    assert sessao.acompanhamento.acabadas


def test_so_o_minimax_tem_niveis_e_a_demonstracao_nao_se_adapta():
    sessao = Sessao(REGRAS, 1, 0, modelo=MODELO, perfil=PerfilDoJogador(desafio=0.0))
    sessao.jogar_contra("utilidade", 1)
    assert sessao.presidentes[RIVAL].forca is None
    sessao.demonstrar(("minimax", "minimax"), 1)
    assert sessao.acompanhamento is None
    assert all(p.forca is None and p.modelo is None for p in sessao.presidentes)


def test_a_missao_anuncia_se_na_mensagem():
    sessao = Sessao(REGRAS, 1, 0)
    for _ in range(REGRAS["missoes"]["primeira"]):
        sessao._jogar(Poupar())
        sessao._jogar(Poupar())
    assert sessao.estado.turno == INICIAL.turno + 5
    assert sessao.mensagem.startswith("Missão nova: Habitação a ")


def test_os_textos_da_adaptacao_cabem_no_painel():
    pygame.font.init()

    def largura(texto, tamanho=13, negrito=False):
        return tema.letra(tamanho, negrito).size(texto)[0]

    for entrada in ENTRADAS:
        texto = estilo.explicar(Sinal(entrada, 1.0, 1.0, 0.5))
        assert largura(texto) <= estilo.LARGURA_TEXTO, texto

    rival = criar("minimax", BASE, 0)
    rival.forca = Forca("x", "X", profundidade=1, folga=10)
    registo = replace(rival.decidir(cenario_sorteado(REGRAS, 1)), estilo_usado=True)
    for id_ in REGRAS["estilos"]:
        titulo = raio_x.esperada(replace(registo, estilo=previsao(id_, 1.0)))
        assert largura(titulo) <= RAIO_X.w - 246 - 14, titulo
    texto = raio_x.trabalho(registo).replace("1 à", "3 à").replace(" 9 nós", " 250 nós")
    assert largura(texto) <= RAIO_X.w - 28

    for forca in ler_forcas(REGRAS):
        titulo = f"Raio-X do rival (Minimax, {forca.nome.lower()})"
        assert RAIO_X.x + 14 + largura(titulo, 16, True) < PESQUISA.x, titulo
    # A barra dos indicadores começa a 204 da margem do painel.
    assert PAINEL.x + 14 + largura("missão: 95 até ao turno 20", 12) < PAINEL.x + 204


def test_a_jogada_sorteada_aparece_sempre_na_comparacao():
    for semente in range(8):
        rival = criar("minimax", BASE, semente)
        rival.forca = Forca("x", "X", profundidade=1, folga=100)
        registo = rival.decidir(cenario_sorteado(REGRAS, semente))
        linhas = raio_x.comparadas(registo)
        assert len(linhas) == raio_x.MAX_CANDIDATAS
        assert registo.accao in [a.jogada for a in linhas]
