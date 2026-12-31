"""Os presidentes, na cidade verdadeira."""

from dataclasses import replace

import pytest

from ecocity.agentes.candidatas import gerar, planear
from ecocity.agentes.presidentes import AGENTES, SEM_TREINO, criar
from ecocity.agentes.rival import proveito, valor_do_dinheiro, vantagem
from ecocity.agentes.sitios import Sitios
from ecocity.logica.conhecimento import carregar_base
from ecocity.logica.conselheiro import aconselhar
from ecocity.nucleo.accoes import Construir, Demolir, Poupar, accoes_legais, aplicar_accao
from ecocity.nucleo.cenario import cenario_sorteado
from ecocity.nucleo.estado import Cidade
from ecocity.nucleo.estradas import contar_saidas
from ecocity.nucleo.indicadores import ids, indicadores
from ecocity.nucleo.regras import Regras
from testes.fabrica import INICIAL, REGRAS, espelhar, habitada, montar
from testes.test_partida import _partida

BASE = carregar_base(REGRAS)


def com_minimax(**opcoes):
    return Regras(REGRAS.dados | {"minimax": REGRAS["minimax"] | opcoes})


def cidades(quantas, salto=7):
    """Estados de partidas entre um Reactivo e um Aleatório, em fases diferentes."""
    escolhidas = []
    for semente in range(quantas):
        presidentes = criar("reactivo", BASE, 0), criar("aleatorio", BASE, semente)
        estado = cenario_sorteado(REGRAS, semente)
        for _ in range((semente * salto) % 38):
            if estado.resultado is None:
                estado = aplicar_accao(estado, presidentes[estado.jogador].escolher(estado))
        if estado.resultado is None:
            escolhidas.append(estado)
    return escolhidas


def test_o_treino_muda_as_jogadas_do_q_learning():
    """O mesmo agente com e sem a tabela: só o treinado conhece as situações."""
    treinado, vazio = criar("qlearning", BASE, 1), criar(SEM_TREINO, BASE, 1)
    assert treinado.decidir(INICIAL).prioridade.conhecida
    assert not vazio.decidir(INICIAL).prioridade.conhecida


@pytest.mark.parametrize("agente", AGENTES)
def test_decide_uma_jogada_permitida_e_repete_a(agente):
    for estado in cidades(5):
        antes = repr(estado)
        registo = criar(agente, BASE, 1).decidir(estado)
        assert registo.accao in accoes_legais(estado)
        assert registo == criar(agente, BASE, 1).decidir(estado)
        assert repr(estado) == antes
        assert registo.agente == agente


def test_candidatas_sao_poucas_permitidas_e_nunca_trancam_a_cidade():
    for estado in cidades(20):
        parecer, sitios = aconselhar(estado, estado.jogador, BASE), Sitios(estado)
        candidatas = gerar(estado, parecer, sitios, planear(estado, parecer, sitios))
        assert len(candidatas) == len(set(candidatas)) <= REGRAS["minimax"]["max_candidatas"]
        assert candidatas[-1] == Poupar()
        assert set(candidatas) <= set(accoes_legais(estado))
        for c in candidatas:
            if isinstance(c, Construir):
                assert contar_saidas(estado, estado.jogador, c.casa) >= 12


@pytest.mark.parametrize("agente", ["utilidade", "minimax"])
def test_uma_cidade_sem_casas_comeca_por_uma_habitacao(agente):
    """A lógica pede primeiro água e luz. Sem gente, o IDS era zero e poupava-se até ao fim."""
    estado = cenario_sorteado(REGRAS, 41)
    assert "habitacao" not in {tipo for _, tipo in estado.do_jogador(0)}
    accao = criar(agente, BASE, 1).decidir(estado).accao
    assert isinstance(accao, Construir) and accao.tipo == "habitacao"


def test_o_plano_do_csp_da_a_primeira_casa_de_cada_edificio():
    estado = habitada([("habitacao", (6, 5))], turno=4, cidades=(Cidade(2000), Cidade(600)))
    parecer, sitios = aconselhar(estado, 0, BASE), Sitios(estado)
    plano = planear(estado, parecer, sitios)
    assert plano.tipos == tuple(c.tipo for c in parecer.a_construir)[: len(plano.tipos)]
    primeiras = {}
    for c in gerar(estado, parecer, sitios, plano):
        if isinstance(c, Construir):
            primeiras.setdefault(c.tipo, c.casa)
    assert all(primeiras[t] == c for t, c in zip(plano.tipos, plano.casas, strict=True))


def test_contar_saidas_ve_quando_a_avenida_fica_cheia():
    """O que aconteceu a um agente que só seguia os conselhos: deixou de poder construir."""
    volta = [(x, y) for x in range(5, 9) for y in (5, 7)]
    cheia = montar([("parque", c) for c in volta])
    assert contar_saidas(cheia, 0, (4, 6)) == 11  # só sobra a margem do outro lado da ponte
    assert contar_saidas(montar([("parque", c) for c in volta[1:]]), 0, (4, 6)) > 12
    assert Sitios(cheia).tranca((4, 6))
    # O rival constrói ao lado da última saída, mas não em cima dela.
    escolhida = criar("minimax", BASE, 0).escolher(cheia)
    assert contar_saidas(cheia, 0, escolhida.casa) > 12


def test_o_que_mais_polui_as_habitacoes_pode_ser_demolido():
    estado = habitada([("habitacao", (6, 5)), ("industria", (5, 7)), ("industria", (0, 0))])
    parecer = aconselhar(estado, 0, BASE)
    assert Demolir((5, 7)) in gerar(estado, parecer, Sitios(estado))


def test_vantagem_segue_o_exemplo_do_documento():
    estado = habitada([("habitacao", (6, 5))])
    # As duas têm 350 moedas; a primeira recebe mais 7 por turno: 5 x 7 x 0,02 = 0,7 pontos.
    esperado = ids(estado, 0) - ids(estado, 1) + 0.1 * estado.rio + 0.7
    assert vantagem(estado, 0) == pytest.approx(esperado)
    divida = replace(estado, cidades=(replace(estado.cidades[0], saldo=-1), estado.cidades[1]))
    perdido = valor_do_dinheiro(estado, 0) - valor_do_dinheiro(divida, 0)
    assert vantagem(divida, 0) == pytest.approx(esperado - perdido - 20)
    assert vantagem(replace(estado, rio=0.0), 0) == vantagem(replace(estado, rio=0.0), 1) == -1000
    falida = replace(estado, cidades=(Cidade(-5, 3), Cidade(9)))
    assert vantagem(falida, 0) < -900 < 900 < vantagem(falida, 1)


def test_utilidade_escolhe_o_maior_proveito_e_so_olha_um_passo():
    for estado in cidades(8):
        registo = criar("utilidade", BASE, 0).decidir(estado)
        assert registo.analise.profundidade == 1
        raiz = replace(estado, regras=REGRAS.estimadas)
        depois = [aplicar_accao(raiz, a.jogada) for a in registo.analise.avaliadas]
        # A cidade 1 ainda espera pela jogada da outra para ver o fim do dia.
        depois = [aplicar_accao(e, Poupar()) if e.jogador == 1 else e for e in depois]
        assert registo.analise.melhor.valor == max(proveito(e, estado.jogador) for e in depois)


@pytest.mark.parametrize("agente", ["utilidade", "minimax"])
def test_os_dois_lados_avaliam_a_cidade_a_mesma_hora(agente):
    """Num mapa em espelho, jogar primeiro ou depois tem de dar as mesmas notas."""
    regras = com_minimax(profundidade=1)
    for semente in range(6):
        inicio = replace(cenario_sorteado(REGRAS, semente), regras=regras)
        notas = [
            sorted(a.valor for a in criar(agente, BASE, 0).decidir(estado).analise.avaliadas)
            for estado in (inicio, replace(inicio, jogador=1))
        ]
        assert notas[0] == pytest.approx(notas[1])


@pytest.mark.parametrize(("profundidade", "quantas"), [(2, 16), (3, 3)])
def test_na_cidade_os_cortes_nao_mudam_o_valor(profundidade, quantas):
    """Aqui poucos, para ser rápido. ``scripts.medir_minimax`` repete-o em 200 cidades."""
    nos = []
    for estado in cidades(quantas, salto=11):
        com, sem = (
            criar("minimax", BASE, 0).decidir(
                replace(
                    estado,
                    regras=com_minimax(
                        profundidade=profundidade, cortes_alfa_beta=c, max_nos_minimax=9999
                    ),
                )
            )
            for c in (True, False)
        )
        assert com.analise.melhor.valor == sem.analise.melhor.valor
        nos += com.analise.nos, sem.analise.nos
    assert sum(nos[::2]) < sum(nos[1::2])


def test_minimax_vence_o_aleatorio_dos_dois_lados():
    for lado in (0, 1):
        presidentes = [criar("aleatorio", BASE, 5), criar("aleatorio", BASE, 5)]
        presidentes[lado] = criar("minimax", BASE, 0)
        estado = cenario_sorteado(REGRAS, 5)
        while estado.resultado is None:
            estado = aplicar_accao(estado, presidentes[estado.jogador].escolher(estado))
        assert estado.resultado.vencedor == lado


def test_cenario_e_um_espelho_e_depende_so_da_semente():
    vistos = set()
    for semente in range(20):
        estado = cenario_sorteado(REGRAS, semente)
        assert estado == cenario_sorteado(REGRAS, semente)
        meus, dele = (sorted(estado.do_jogador(j)) for j in (0, 1))
        assert len(meus) == REGRAS["cenario"]["edificios"]
        assert sorted((c, t) for t, c in espelhar([(t, c) for c, t in dele])) == meus
        assert ids(estado, 0) == ids(estado, 1)
        assert not set(estado.edificios) & estado.estradas
        assert estado.cidades == INICIAL.cidades
        vistos.add(tuple(meus))
    assert len(vistos) == 20


def test_guardar_o_dia_dos_cidadaos_nao_muda_nenhuma_nota():
    """As contas guardadas de um estado para o outro dão o mesmo que fazê-las de novo."""
    for semente in range(6):
        for estado in _partida(semente):
            limpo = replace(estado, dias={})
            for jogador in (0, 1):
                assert indicadores(estado, jogador) == indicadores(limpo, jogador)


def test_estimar_trajectos_nao_toca_na_partida():
    estado = habitada([("habitacao", (6, 5)), ("industria", (6, 3))])
    certo = ids(estado, 0)
    imaginado = replace(estado, regras=REGRAS.estimadas)
    assert ids(imaginado, 0) > certo  # a direito é mais perto do que pelas ruas
    assert ids(replace(estado), 0) == certo
