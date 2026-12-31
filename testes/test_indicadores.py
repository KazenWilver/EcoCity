from dataclasses import astuple, replace

import pytest

from ecocity.agentes.cidadao import bairros
from ecocity.nucleo.indicadores import Indicadores, combinar, ids, indicadores
from testes.fabrica import REGRAS, espelhar, habitada, montar

BAIRRO = [
    ("habitacao", (6, 5)),
    ("habitacao", (5, 5)),
    ("comercio", (7, 5)),
    ("industria", (0, 6)),
    ("parque_solar", (4, 7)),
    ("eta", (7, 7)),
    ("parque", (6, 4)),
]


@pytest.mark.parametrize(
    ("valores", "esperado"), [((90, 90, 90, 90, 90, 20), 60.8), ((75,) * 6, 75.0)]
)
def test_exemplos_de_ids_do_plano(valores, esperado):
    assert round(combinar(Indicadores(*valores), **REGRAS["ids"]), 1) == esperado


def test_cidade_sem_moradores_vale_zero():
    assert ids(montar(), 0) == 0
    assert ids(montar([("parque_solar", (0, 0)), ("eta", (0, 1))]), 0) == 0


def test_habitacao_compara_lugares_com_procura():
    # Turno 4: 4 lugares para 9 pessoas.
    nota = indicadores(habitada([("habitacao", (6, 5))], turno=4), 0).habitacao
    assert nota == pytest.approx(100 * 4 / 9)


def test_transportes_e_a_media_da_nota_do_trajecto():
    # Só o trabalhador e a família saem. Os outros dois ficam em casa e contam zero.
    estado = habitada([("habitacao", (6, 5)), ("industria", (6, 7))])
    trajecto = 1 - 4 / 24  # dois passos de custo 2, pela rua
    assert indicadores(estado, 0).transportes == pytest.approx(100 * 2 * trajecto / 4)


def test_paragem_melhora_os_transportes():
    cidade = [("habitacao", (6, 5)), ("industria", (0, 5))]
    sem = indicadores(habitada(cidade), 0).transportes
    com = indicadores(habitada([*cidade, ("paragem", (4, 7))]), 0).transportes
    assert com > sem


def test_sem_emprego_nao_ha_trajecto():
    assert indicadores(habitada([("habitacao", (6, 5))]), 0).transportes == 0


def test_exemplo_da_energia_em_decisoes():
    # Consumo pequeno, para sobrar energia: só conta a fracção renovável, 20/36.
    cidade = [("habitacao", (6, 5)), ("central_gasoleo", (0, 0))]
    cidade += [("parque_solar", (0, 1)), ("parque_solar", (0, 2))]
    assert indicadores(habitada(cidade), 0).energia == pytest.approx(91.1, abs=0.05)


def test_clinica_so_conta_perto():
    base = indicadores(habitada(BAIRRO), 0).qualidade_vida
    perto = indicadores(habitada([*BAIRRO, ("clinica", (5, 4))]), 0).qualidade_vida
    longe = indicadores(habitada([*BAIRRO, ("clinica", (0, 0))]), 0).qualidade_vida
    assert perto > base
    assert perto > longe


def test_mapa_e_justo_para_os_dois_lados():
    estado = habitada(BAIRRO, espelhar(BAIRRO), turno=4)
    assert ids(estado, 0) > 0
    assert astuple(indicadores(estado, 0)) == pytest.approx(astuple(indicadores(estado, 1)))


def test_rio_degradado_baixa_a_agua():
    estado = habitada([("habitacao", (6, 5)), ("eta", (7, 7))])
    assert indicadores(estado, 0).agua == 100
    # A ETA dá 14 × 5/50 = 1,4 para uma procura de 2.
    assert indicadores(replace(estado, rio=5), 0).agua == pytest.approx(70)


def test_a_saida_de_um_descontente_nunca_sobe_as_notas():
    estado = habitada(BAIRRO)
    cidade = estado.cidades[0]
    pior = min(cidade.moradores, key=lambda c: utilidades(estado)[c.numero])
    ficam = tuple(c for c in cidade.moradores if c != pior)
    sem_ele = replace(cidade, moradores=ficam, sairam=1)
    depois = replace(estado, cidades=(sem_ele, estado.cidades[1]))
    antes, agora = indicadores(estado, 0), indicadores(depois, 0)
    assert agora.qualidade_vida < antes.qualidade_vida
    assert agora.transportes <= antes.transportes


def utilidades(estado):
    escolhas = bairros(estado, 0).decisoes
    pares = zip(estado.cidades[0].moradores, escolhas, strict=True)
    return {c.numero: d.escolhida.utilidade for c, d in pares}
