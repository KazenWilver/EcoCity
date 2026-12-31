from dataclasses import replace

import pytest

from ecocity.logica.percepcao import PREDICADOS, perceber
from ecocity.logica.termos import facto
from testes.fabrica import INICIAL, espelhar, habitada, montar
from testes.test_partida import ORDEM, _partida


def com_saldo(estado, saldo):
    return replace(estado, cidades=(replace(estado.cidades[0], saldo=saldo), estado.cidades[1]))


def test_o_defice_guarda_a_conta_que_se_ve_no_ecra():
    estado = habitada([("habitacao", (6, 5)), ("clinica", (6, 7)), ("eta", (7, 5))])
    factos = perceber(estado, 0)
    assert factos[facto("Defice", "energia", "d1")] == "produz 0, gasta 6"
    assert factos[facto("Grave", "energia", "d1")] == "produz 0, gasta 6"
    assert factos[facto("Suficiente", "agua", "d1")] == "produz 14, gasta 3"
    assert facto("Defice", "agua", "d1") not in factos


@pytest.mark.parametrize(("central", "grave"), [(0, True), (1, False)])
def test_um_defice_so_e_grave_abaixo_do_limiar(central, grave):
    # 12 habitações gastam 24; uma central dá 16, que é mais de metade.
    casas = [("habitacao", (x, y)) for x in (4, 5, 6) for y in (3, 5, 7, 9)]
    factos = perceber(montar(casas + [("central_gasoleo", (0, 0))] * central), 0)
    assert facto("Defice", "energia", "d1") in factos
    assert (facto("Grave", "energia", "d1") in factos) is grave


def test_ar_fraco_depende_do_ar_e_nao_so_da_distancia():
    h, f = (4, 5), (4, 3)
    perto = facto("Perto", h, f)
    sem_parque = perceber(montar([("habitacao", h), ("industria", f)]), 0)
    assert sem_parque[perto] == "a 2 casas"
    assert sem_parque[facto("ArFraco", h)] == "nota 64 em 100"
    com_parque = perceber(montar([("habitacao", h), ("industria", f), ("parque", (4, 6))]), 0)
    assert perto in com_parque
    assert facto("ArFraco", h) not in com_parque


def test_a_poluicao_do_rival_tambem_conta():
    estado = montar([("habitacao", (8, 3))], [("central_gasoleo", (11, 3))])
    assert facto("Perto", (8, 3), (11, 3)) in perceber(estado, 0)


def test_falta_olha_para_a_distancia_e_para_o_dono():
    h = (2, 5)
    longe = montar([("habitacao", h), ("clinica", (8, 6))])  # a 7 casas; o máximo é 6
    perto = montar([("habitacao", h), ("clinica", (7, 6))])
    falta = facto("Falta", "clinica", h)
    assert perceber(longe, 0)[falta] == "até 6 casas"
    assert falta not in perceber(perto, 0)


def test_caro_e_pode_pagar_separam_se_no_saldo():
    factos = perceber(com_saldo(INICIAL, 100), 0)
    assert factos[facto("PodePagar", "industria", "d1")] == "custa 100, há 100"
    assert factos[facto("Caro", "clinica", "d1")] == "custa 110, há 100"


def test_rio_degradado_e_a_descer():
    central = [("central_gasoleo", (0, 0))]
    factos = perceber(montar(central, rio=49.0), 0)
    assert factos[facto("RioDesce", "rio")] == "−0,6 por turno"
    assert factos[facto("RioDegradado", "rio")] == "saúde 49, abaixo de 50"
    assert facto("RioDegradado", "rio") not in perceber(montar(central, rio=50.0), 0)
    assert facto("RioEstavel", "rio") in perceber(montar(rio=100.0), 0)


def test_descontentes_e_perfis_de_cada_habitacao():
    estado = habitada([("habitacao", (6, 5))])
    moradores = estado.cidades[0].moradores
    triste = tuple(replace(m, satisfacao=0.2) if i < 2 else m for i, m in enumerate(moradores))
    estado = replace(
        estado, cidades=(replace(estado.cidades[0], moradores=triste), INICIAL.cidades[1])
    )
    factos = perceber(estado, 0)
    assert factos[facto("Descontente", (6, 5))] == "2 de 4 abaixo de 30"
    perfis = {f.termos[0] for f in factos if f.predicado == "Vive"}
    assert perfis == {"trabalhador", "familia", "estudante", "idoso"}


def test_as_duas_cidades_veem_o_mesmo_em_espelho():
    """Mudam os nomes das cidades e das casas, e mais nada."""
    estado = habitada(ORDEM, espelhar(ORDEM), turno=12)
    troca = {"d1": "d2", "d2": "d1"}

    def virar(termo):
        return (
            estado.regras.mapa.espelho(termo)
            if isinstance(termo, tuple)
            else troca.get(termo, termo)
        )

    um, dois = perceber(estado, 0), perceber(estado, 1)
    assert {facto(f.predicado, *map(virar, f.termos)): m for f, m in um.items()} == dois


@pytest.mark.parametrize("semente", range(8))
def test_so_diz_o_que_esta_declarado_e_nunca_se_contradiz(semente):
    opostos = [
        ("Defice", "Suficiente"), ("Caro", "PodePagar"), ("RioDesce", "RioEstavel"),
        ("PoluicaoAlta", "PoluicaoBaixa"), ("PerdeDinheiro", "GanhaDinheiro"),
    ]  # fmt: skip
    for estado in _partida(semente):
        for jogador in (0, 1):
            factos = perceber(estado, jogador)
            assert all(len(f.termos) == PREDICADOS[f.predicado] for f in factos)
            for a, b in opostos:
                de_a = {f.termos for f in factos if f.predicado == a}
                de_b = {f.termos for f in factos if f.predicado == b}
                assert not de_a & de_b
                assert de_a | de_b or a == "PerdeDinheiro"
