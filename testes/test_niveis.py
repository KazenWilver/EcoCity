"""Os níveis: o que mudam, quando se passam e os enganos do ficheiro."""

import copy
from dataclasses import replace

import pytest

from ecocity.agentes.presidentes import NOMES, criar
from ecocity.agentes.rival import bem_comum
from ecocity.configuracao import ErroConfiguracao, carregar
from ecocity.csp.gerador import comecar, gerar_mundo
from ecocity.logica.conhecimento import carregar_base
from ecocity.nucleo import niveis as modulo
from ecocity.nucleo.accoes import accoes_legais, aplicar_accao
from ecocity.nucleo.ambiente import rio_no_fim, rio_seguinte
from ecocity.nucleo.estado import Cidade, Resultado
from ecocity.nucleo.mapa import Zona
from ecocity.nucleo.niveis import IDS, PIOR, RIO, Meta, carregar_niveis
from ecocity.nucleo.simulacao import FALENCIA, FIM_DOS_TURNOS, RIO_MORTO
from testes.fabrica import INICIAL, REGRAS, espelhar, habitada, montar

BASE = carregar_base(REGRAS)
NIVEIS = carregar_niveis(REGRAS, NOMES)
ULTIMO = NIVEIS["cidade_equilibrada"]
EQUIPA = NIVEIS["salvar_o_rio"]
FIM_A_GANHAR = Resultado(FIM_DOS_TURNOS, 0)


def test_ha_cinco_niveis_e_um_modo_de_equipa():
    assert len([n for n in NIVEIS.values() if not n.equipa]) == 5
    assert [n.id for n in NIVEIS.values() if n.equipa] == ["salvar_o_rio"]
    assert [n.id for n in NIVEIS.values() if n.guia] == ["bairro_novo"]


@pytest.mark.parametrize("nivel", NIVEIS.values(), ids=list(NIVEIS))
def test_cada_nivel_comeca_igual_para_os_dois_lados(nivel):
    estado, _ = comecar(REGRAS, nivel, "equilibrado", BASE, 3, 0.5)
    assert estado.regras.turnos == nivel.turnos
    assert estado.cidades[0].saldo == estado.cidades[1].saldo
    mapa = estado.regras.mapa
    for casa, edificio in estado.edificios.items():
        assert estado.edificios[mapa.espelho(casa)].tipo == edificio.tipo
    assert REGRAS.turnos == 20  # as regras do jogo livre não mudam


def test_o_desafio_decide_quantos_eventos_ha():
    nivel = NIVEIS["cacimbo"]
    menos, mais = nivel.eventos["quantos"]
    contas = [len(nivel.agenda(REGRAS, 1, d)) for d in (0.0, 1.0)]
    assert contas == [menos, mais]
    assert NIVEIS["bairro_novo"].agenda(REGRAS, 1, 1.0) == ()


def test_para_passar_e_preciso_vencer_e_cumprir():
    nivel = replace(NIVEIS["rio_partilhado"], objectivo=(Meta(RIO, 65),))
    assert not nivel.passou(replace(INICIAL, rio=90.0), 0)  # ainda não acabou
    assert nivel.passou(replace(INICIAL, rio=64.96, resultado=FIM_A_GANHAR), 0)  # lê-se 65,0
    assert not nivel.passou(replace(INICIAL, rio=64.9, resultado=FIM_A_GANHAR), 0)
    perdeu = Resultado(FIM_DOS_TURNOS, 1)
    assert not nivel.passou(replace(INICIAL, rio=90.0, resultado=perdeu), 0)
    # Se o rival faliu a meio, não houve tempo para cumprir.
    assert nivel.passou(replace(INICIAL, rio=10.0, resultado=Resultado(FALENCIA, 0)), 0)


def test_em_equipa_conta_a_cidade_mais_fraca_e_ninguem_ganha_sozinho():
    cidade = [("habitacao", (6, 5)), ("eta", (7, 4)), ("comercio", (6, 4))]
    estado = habitada(cidade, turno=6, rio=90.0)
    medidas = {m.area: v for m, v in EQUIPA.medir(estado, 0)}
    assert medidas == {m.area: v for m, v in EQUIPA.medir(estado, 1)}
    so_a_minha = dict((m.area, v) for m, v in replace(EQUIPA, equipa=False).medir(estado, 0))
    assert medidas[IDS] < so_a_minha[IDS]
    facil = replace(EQUIPA, objectivo=(Meta(RIO, 60),))
    # O vencedor não interessa: só o rio.
    assert facil.passou(replace(estado, resultado=Resultado(FIM_DOS_TURNOS, 1)), 0)
    assert not facil.passou(replace(estado, resultado=Resultado(RIO_MORTO, None)), 0)


def test_o_rio_no_fim_soma_os_turnos_que_faltam():
    margem = next(c for c in REGRAS.mapa.terreno_de(0) if REGRAS.mapa.zona(c) is Zona.MARGEM)
    estado = montar([("parque", margem)], turno=11, rio=40.0)
    ritmo = rio_seguinte(estado) - 40.0
    assert ritmo == 2.0  # recupera 1 sozinho e 1 pelo mangal
    assert rio_no_fim(estado) == 40.0 + 10 * ritmo
    assert rio_no_fim(replace(estado, resultado=FIM_A_GANHAR)) == 40.0
    poluido = montar([("industria", (2, 2)), ("central_gasoleo", (3, 2))], turno=1, rio=10.0)
    assert rio_no_fim(poluido) < 0


def test_o_bem_comum_e_igual_para_os_dois_e_sobe_com_o_mais_fraco():
    forte = [("habitacao", (6, 5)), ("eta", (7, 4)), ("comercio", (6, 4))]
    desigual = habitada(forte, turno=6)
    iguais = habitada(forte, espelhar(forte), turno=6)
    assert bem_comum(desigual, 0) == bem_comum(desigual, 1)
    assert bem_comum(iguais, 0) > bem_comum(desigual, 0)
    falida = replace(iguais, cidades=(iguais.cidades[0], Cidade(-5, turnos_negativos=3)))
    assert bem_comum(falida, 0) < -100


def test_o_parceiro_salva_um_rio_que_um_presidente_ao_acaso_deixa_morrer():
    def rio_com(outro):
        estado, _ = comecar(REGRAS, EQUIPA, "equilibrado", BASE, 1, 0.5)
        presidentes = criar("reactivo", BASE, 0), criar(outro, BASE, 1)
        while estado.resultado is None:
            estado = aplicar_accao(estado, presidentes[estado.jogador].escolher(estado))
        return estado.rio

    assert rio_com("parceiro") >= 60 > rio_com("aleatorio")


# O mundo personalizado


@pytest.mark.parametrize("estilo", REGRAS["estilos"])
def test_o_mundo_tem_solucao_e_ela_cumpre_o_objectivo(estilo):
    regras = ULTIMO.preparar(REGRAS)
    for semente in range(6):
        mundo = gerar_mundo(regras, ULTIMO, estilo, BASE, semente)
        assert mundo == gerar_mundo(regras, ULTIMO, estilo, BASE, semente)
        meus = sorted(tipo for _, tipo in mundo.estado.do_jogador(0))
        assert meus == sorted(ULTIMO.mundos[estilo]["herda"])
        # Joga-se outra vez a solução, só com as regras do jogo.
        estado, por_fazer = mundo.estado, list(mundo.solucao)
        while estado.resultado is None:
            accao = next((a for a in por_fazer if a in accoes_legais(estado)), None)
            if estado.jogador == 1 or accao is None:
                accao = next(a for a in accoes_legais(estado) if type(a).__name__ == "Poupar")
            else:
                por_fazer.remove(accao)
            estado = aplicar_accao(estado, accao)
        assert not por_fazer
        assert ULTIMO.cumprido(estado, 0)


def test_estilos_e_sementes_diferentes_dao_mundos_diferentes():
    regras = ULTIMO.preparar(REGRAS)
    por_estilo = [gerar_mundo(regras, ULTIMO, e, BASE, 1).estado for e in REGRAS["estilos"]]
    assert len({tuple(sorted(t for _, t in e.do_jogador(0))) for e in por_estilo}) == 4
    assert len({e.rio for e in por_estilo}) == 4
    por_semente = [gerar_mundo(regras, ULTIMO, "social", BASE, s).estado for s in range(4)]
    assert len({frozenset(e.edificios) for e in por_semente}) == 4


# Enganos no ficheiro


@pytest.mark.parametrize(
    ("nivel", "mudanca"),
    [
        ("bairro_novo", {"turnos": 0}),
        ("bairro_novo", {"turnos": 10.5}),
        ("bairro_novo", {"rival": "ninguem"}),
        ("bairro_novo", {"objectivo": {}}),
        ("bairro_novo", {"objectivo": {"dinheiro": 50}}),
        ("bairro_novo", {"objectivo": {PIOR: 101}}),
        ("bairro_novo", {"regras": {"minimax": {"profundidade": 1}}}),
        ("bairro_novo", {"regras": {"rio": {"cor": 1}}}),
        ("bairro_novo", {"cor": "azul"}),
        ("cacimbo", {"forca": {"profundidade": 0, "folga": 5}}),
        ("cacimbo", {"forca": {"profundidade": 2, "folga": "muita"}}),
        ("cacimbo", {"forca": {"folga": 5}}),
        ("cacimbo", {"eventos": {"tipos": ["sismo"], "quantos": [1, 2]}}),
        ("cacimbo", {"eventos": {"tipos": ["seca"], "quantos": [3, 2]}}),
        ("cidade_equilibrada", {"mundos": {"social": {}}}),
        ("cidade_equilibrada", {"regras": {"desafio": {"curva": []}}}),
        ("cidade_equilibrada", {"regras": {"forcas": {"forte": {"nome": "Forte"}}}}),
    ],
)
def test_um_engano_no_ficheiro_diz_qual_e_o_nivel(monkeypatch, nivel, mudanca):
    dados = copy.deepcopy(carregar("niveis"))
    dados[nivel] |= mudanca
    monkeypatch.setattr(modulo, "carregar", lambda _: dados)
    with pytest.raises(ErroConfiguracao, match=nivel):
        carregar_niveis(REGRAS, NOMES)
