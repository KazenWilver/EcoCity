import random
from dataclasses import replace

import pytest

from ecocity.interface.sessao import DEMOLIR, HUMANO, MELHORAR, POUPAR, RIVAL, Quem, Sessao
from ecocity.nucleo.estado import Cidade, Resultado
from testes.fabrica import REGRAS, espelhar, habitada, montar

ATRASO = 700


@pytest.fixture
def sessao():
    return Sessao(REGRAS, semente=1, atraso_rival_ms=ATRASO)


def test_construir_gasta_o_custo_previsto(sessao):
    sessao.escolher("habitacao")
    previsao = sessao.prever((6, 3))
    assert previsao.legal
    assert previsao.texto == "60 + 10 de estrada = 70 moedas"
    assert len(previsao.estrada) == 2
    sessao.clicar_casa((6, 3))
    assert sessao.estado.cidades[HUMANO].saldo == 350 - 70
    assert sessao.escolha is None


def test_casas_em_destaque_sao_as_que_a_previsao_aceita(sessao):
    sessao.escolher("escola")
    mapa = REGRAS.mapa
    todas = [(x, y) for x in range(mapa.colunas) for y in range(mapa.linhas)]
    assert {c for c in todas if sessao.prever(c).legal} == sessao.casas_legais["escola"]


def test_clique_ilegal_mostra_o_motivo_e_nao_muda_o_estado(sessao):
    antes = sessao.estado
    sessao.escolher("escola")
    sessao.clicar_casa((15, 2))
    assert sessao.estado is antes
    assert sessao.mensagem == "Essa casa é do distrito do adversário."
    assert sessao.escolha == "escola"


def test_clicar_no_mapa_sem_escolher_explica_o_que_fazer(sessao):
    sessao.clicar_casa((3, 3))
    assert "Escolhe primeiro" in sessao.mensagem


def test_rival_so_joga_depois_da_espera(sessao):
    sessao.escolher(POUPAR)
    sessao.passar_tempo(ATRASO - 1)
    assert sessao.estado.jogador == RIVAL
    sessao.passar_tempo(1)
    assert sessao.vez_do_humano
    assert sessao.estado.turno == 2
    assert sessao.vista.turno == 1


def test_duplo_clique_nao_gasta_dois_turnos(sessao):
    sessao.escolher(POUPAR)
    sessao.escolher(POUPAR)
    sessao.clicar_casa((6, 3))
    assert [j.jogador for j in sessao.jogadas] == [HUMANO]


def test_sem_dinheiro_diz_quanto_falta(sessao):
    sessao._mudar(montar(cidades=(Cidade(100), Cidade(600))))
    sessao.escolher("parque_solar")
    assert sessao.escolha is None
    assert sessao.mensagem == "Parque solar custa 160 moedas e só tens 100."


def test_demolir(sessao):
    sessao.escolher(DEMOLIR)
    assert "Ainda não tens" in sessao.mensagem
    sessao._mudar(montar([("escola", (6, 5))], [("escola", (13, 5))]))
    sessao.escolher(DEMOLIR)
    assert not sessao.prever((13, 5)).legal
    assert not sessao.prever((0, 0)).legal
    assert sessao.prever((6, 5)).legal
    sessao.clicar_casa((6, 5))
    assert (6, 5) not in sessao.estado.edificios
    assert sessao.jogadas[-1].texto == "Demoliu Escola"


@pytest.mark.parametrize(
    ("campos", "titulo", "trecho"),
    [
        ({"rio": 0.0, "resultado": Resultado("", None)}, "Perderam as duas", "rio"),
        ({"resultado": Resultado("", 0)}, "Ganhaste", "maior IDS"),
        ({"resultado": Resultado("", None)}, "Empate", "maior IDS"),
        (
            {"cidades": (Cidade(-9, 3), Cidade(9)), "resultado": Resultado("", 1)},
            "Ganhou o rival",
            "A tua cidade foi à falência",
        ),
        (
            {"cidades": (Cidade(-9, 3), Cidade(-9, 3)), "resultado": Resultado("", None)},
            "Ninguém ganhou",
            "As duas",
        ),
    ],
)
def test_desfecho_explica_quem_ganhou_e_porque(sessao, campos, titulo, trecho):
    sessao._mudar(replace(montar(), **campos))
    desfecho = sessao.desfecho()
    assert titulo in desfecho.titulo
    assert trecho in desfecho.explicacao


def test_depois_do_fim_nada_muda_ate_recomecar(sessao):
    acaso = random.Random(3)
    while not sessao.acabou:
        if sessao.vez_do_humano:
            sessao.escolher(acaso.choice([*REGRAS.edificios, DEMOLIR, POUPAR]))
            if sessao.escolha:
                casas = sessao.casas_legais[sessao.escolha]
                sessao.clicar_casa(acaso.choice(sorted(casas)))
        sessao.passar_tempo(ATRASO)
    final = sessao.estado
    sessao.escolher(POUPAR)
    sessao.clicar_casa((3, 3))
    sessao.passar_tempo(9999)
    assert sessao.estado is final
    sessao.recomecar()
    assert sessao.estado.turno == 1
    assert sessao.semente == 2
    assert not sessao.jogadas


def test_comparar_algoritmos_usa_a_estrada_da_jogada(sessao):
    sessao.escolher("parque")
    previsao = sessao.prever((3, 2))
    medidas = sessao.comparar_algoritmos((3, 2))
    assert [m.algoritmo for m in medidas] == ["bfs", "dfs", "ucs", "gulosa", "a_estrela"]
    (em_uso,) = [m for m in medidas if m.em_uso]
    assert em_uso.casas_novas == len(previsao.estrada)
    assert sessao.comparar_algoritmos((15, 3)) == []  # distrito do rival
    assert sessao.comparar_algoritmos((6, 6)) == []  # já é rua


HABITACAO = [("habitacao", (6, 5))]


def test_cada_clique_na_habitacao_mostra_o_morador_seguinte(sessao):
    sessao._mudar(habitada(HABITACAO, espelhar(HABITACAO)))
    vistos = []
    for _ in range(5):
        sessao.clicar_casa((6, 5))
        vistos.append(sessao.seguido.numero)
    assert vistos == [1, 2, 3, 4, 1]
    sessao.clicar_casa(REGRAS.mapa.espelho((6, 5)))  # também se vê a cidade do rival
    assert sessao.seguido == Quem(RIVAL, 1)
    sessao.seguir(None)
    assert sessao.ficha() is None


def test_ficha_mostra_todas_as_opcoes_e_a_escolhida(sessao):
    sessao._mudar(habitada([*HABITACAO, ("industria", (6, 7)), ("parque", (7, 5))]))
    sessao.clicar_casa((6, 5))
    ficha = sessao.ficha()
    assert ficha.perfil.id == "trabalhador"
    opcoes = {o.destino and o.destino.actividade: o.utilidade for o in ficha.decisao.opcoes}
    assert set(opcoes) == {None, "emprego", "parque"}
    assert ficha.decisao.escolhida.utilidade == max(opcoes.values())


def test_com_um_edificio_escolhido_o_clique_constroi(sessao):
    sessao._mudar(habitada(HABITACAO))
    sessao.escolher("parque")
    sessao.clicar_casa((6, 5))
    assert sessao.seguido is None
    assert "ocupada" in sessao.mensagem


def test_avisa_quem_saiu_e_fecha_a_ficha(sessao):
    estado = habitada(HABITACAO)
    cidade = estado.cidades[HUMANO]
    moradores = tuple(replace(c, satisfacao=0.0, turnos_mal=2) for c in cidade.moradores)
    sessao._mudar(
        replace(estado, cidades=(replace(cidade, moradores=moradores), estado.cidades[RIVAL]))
    )
    sessao.clicar_casa((6, 5))
    sessao.escolher(POUPAR)
    sessao.passar_tempo(ATRASO)
    assert "por viver mal: Kiala (trabalhador), Nzinga (família) e mais 2" in sessao.mensagem
    assert sessao.seguido is None
    sessao.escolher(POUPAR)
    assert not sessao.novidade


def test_demolir_a_unica_habitacao_diz_que_ficaram_sem_tecto(sessao):
    sessao._mudar(habitada(HABITACAO))
    sessao.escolher(DEMOLIR)
    sessao.clicar_casa((6, 5))
    assert "Saíram por ficar sem habitação" in sessao.novidade


def cercar(sessao, menos=()):
    """Edifícios teus em todas as casas encostadas às tuas ruas, menos nas de ``menos``."""
    mapa, inicial = REGRAS.mapa, montar()
    a_volta = sorted(
        {
            vizinha
            for rua in inicial.estradas
            for vizinha in mapa.vizinhas(rua)
            if mapa.pode_construir(HUMANO, vizinha) and inicial.livre(vizinha)
        }
    )
    sessao._mudar(montar([("comercio", c) for c in a_volta if c not in menos]))
    return a_volta


def test_rua_tapada_diz_porque_e_como_se_sai(sessao):
    a_volta = cercar(sessao)
    assert not sessao.disponivel("habitacao")
    casa, abertas = sessao.saida
    assert casa in a_volta and abertas > 1
    assert "Rua tapada" in sessao.mensagem and str(casa) in sessao.mensagem
    sessao.escolher(DEMOLIR)
    sessao.clicar_casa(casa)
    while not sessao.vez_do_humano:
        sessao.passar_tempo(ATRASO)
    assert sessao.saida is None and sessao.disponivel("habitacao")


def test_a_previsao_avisa_antes_de_tapar_a_ultima_saida(sessao):
    ultima = cercar(sessao)[0]
    cercar(sessao, menos=[ultima])
    assert sessao.saida is None
    sessao.escolher("comercio")
    assert "tapa a última saída" in sessao.prever(ultima).texto
    longe = max(sessao.casas_legais["comercio"], key=lambda c: abs(c[0] - ultima[0]))
    assert "tapa" not in sessao.prever(longe).texto


def test_melhorar_pelo_menu(sessao):
    assert not sessao.disponivel(MELHORAR)
    sessao.escolher(MELHORAR)
    assert sessao.aviso == "Não tens edifícios por melhorar."
    sessao.escolher("habitacao")
    sessao.clicar_casa((6, 3))
    sessao.passar_tempo(10_000)
    sessao.escolher(MELHORAR)
    assert sessao.casas_legais[MELHORAR] == {(6, 3)}
    previsao = sessao.prever((6, 3))
    assert previsao.legal and previsao.texto.startswith("Prédio, 70 moedas: +3 moradores")
    assert not sessao.prever((5, 5)).legal
    saldo = sessao.estado.cidades[HUMANO].saldo
    sessao.clicar_casa((6, 3))
    assert sessao.estado.cidades[HUMANO].saldo == saldo - 70
    assert sessao.jogadas[-1].texto == "Melhorou para Prédio"
