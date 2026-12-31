import random
from dataclasses import replace

import pytest

from ecocity.interface.sessao import DEMOLIR, HUMANO, POUPAR, RIVAL, Sessao
from ecocity.nucleo.estado import Cidade, Resultado
from testes.fabrica import REGRAS, montar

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
    assert sessao.estado.cidades[HUMANO].saldo == 600 - 70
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
    assert sessao.ultima_do_rival.turno == 1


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
