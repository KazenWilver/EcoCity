"""A base de conhecimento do jogo e os conselhos que saem dela."""

import re
from dataclasses import replace

import pytest

from ecocity.configuracao import ErroConfiguracao, carregar
from ecocity.interface.sessao import Sessao
from ecocity.logica.conhecimento import (
    CONSELHOS,
    EVITA,
    POUPA,
    RECOMENDA,
    URGENTE,
    carregar_base,
    ler_base,
)
from ecocity.logica.conselheiro import Parecer, Porque, aconselhar
from ecocity.logica.percepcao import PREDICADOS, nomes_fixos
from ecocity.logica.termos import facto
from ecocity.nucleo.regras import Regras
from testes.fabrica import INICIAL, REGRAS, espelhar, habitada, montar
from testes.test_partida import ORDEM, _partida

BASE = carregar_base(REGRAS)
H, F = (4, 5), (4, 3)
DOENTE = [("habitacao", H), ("industria", F)]


def parecer(estado, jogador=0, base=BASE) -> Parecer:
    return aconselhar(estado, jogador, base)


def tipos(p: Parecer, grau: str) -> set[str]:
    return {c.tipo for c in p.conselhos if c.grau == grau}


def regras_ate_ao_fundo(porque: Porque) -> list[str]:
    """As regras do ramo mais alto, de cima para baixo."""
    if porque.regra is None:
        return []
    return [porque.regra, *regras_ate_ao_fundo(max(porque.ramos, key=lambda r: r.altura))]


# Porta de saída da Parte 6


def test_deduz_a_clinica_urgente_em_tres_passos():
    p = parecer(habitada(DOENTE))
    urgente = facto(URGENTE, "clinica", H)
    assert urgente in p.saber
    porque = p.porque(urgente)
    assert porque.altura == 3
    assert regras_ate_ao_fundo(porque) == ["R3", "R2", "R1"]
    assert porque.frase == "é urgente construir uma clínica para a habitação (4, 5)"
    frases = [r.frase for r in porque.ramos[0].ramos[0].ramos]
    assert frases == [
        "o ar da habitação (4, 5) é fraco (nota 64 em 100)",
        "a poluição da indústria (4, 3) chega à habitação (4, 5) (a 2 casas)",
        "a indústria (4, 3) polui (emite 6 por turno)",
    ]
    assert p.casas(urgente) == {H, F}


@pytest.mark.parametrize(
    "cidade",
    [
        [("habitacao", H)],  # sem indústria
        [*DOENTE, ("parque", (4, 6))],  # com um parque ao lado, o ar fica limpo
        [*DOENTE, ("clinica", (6, 7))],  # já há clínica
    ],
)
def test_sem_uma_premissa_a_clinica_deixa_de_ser_urgente(cidade):
    # Com ``montar`` não há moradores, por isso só o ar pode tornar a clínica urgente.
    assert facto(URGENTE, "clinica", H) in parecer(montar(DOENTE)).saber
    assert facto(URGENTE, "clinica", H) not in parecer(montar(cidade)).saber


def test_uma_regra_nova_no_ficheiro_funciona_sem_mexer_no_motor():
    dados = carregar("conhecimento")
    dados["regras"]["R99"] = "RiscoSaude(h) e Vive(familia, h) => PodeMudarSe(h)"
    p = parecer(habitada(DOENTE), base=ler_base(dados, REGRAS))
    novo = facto("PodeMudarSe", H)
    assert p.porque(novo).altura == 3
    assert p.dizer(novo) == "PodeMudarSe((4, 5))"  # ainda sem frase
    assert facto("PodeMudarSe", H) not in parecer(habitada(DOENTE)).saber


def test_desligar_uma_regra_faz_desaparecer_a_conclusao():
    """Na defesa pode apagar-se a R1. As que dependem dela ficam, e não disparam."""
    dados = carregar("conhecimento")
    del dados["regras"]["R1"]
    p = parecer(habitada(DOENTE), base=ler_base(dados, REGRAS))
    assert facto(URGENTE, "clinica", H) not in p.saber
    assert not {"R2", "R3", "R6", "R7"} & set(p.saber.regras_usadas)


# O ficheiro


def test_ha_pelo_menos_20_regras_e_todas_tem_frase():
    assert len(BASE.regras) >= 20
    ditos = {a.predicado for r in BASE.regras for a in (*r.premissas, r.conclusao)}
    assert ditos <= set(BASE.frases)
    assert set(BASE.frases) <= {*PREDICADOS, *(r.conclusao.predicado for r in BASE.regras)}
    assert set(BASE.nomes) == nomes_fixos(REGRAS)


@pytest.mark.parametrize(
    ("regra", "motivo"),
    [
        ("Falta(clinca, h) => MalServido(h, h)", "não existe 'clinca'. Querias dizer clinica"),
        ("Flta(clinica, h) => MalServido(h, h)", "nem percebe Flta. Querias dizer Falta"),
        ("Falta(h) => RiscoSaude(h)", "Falta leva 2"),
        ("Falta(s, h) => RiscoSaude(h, s)", "RiscoSaude leva 1"),
        ("Falta(s, h) => Urgente(h)", "Urgente leva 2"),
        ("Falta(s, h) => Urgente(rio, h)", "um conselho é sobre um edifício"),
        ("Falta(s, h) => Urgente(t, h)", "t aparece na conclusão"),
        ("Falta(s, h)", "falta '=>'"),
        (3, "falta '=>'"),
    ],
)
def test_engano_numa_regra_da_erro_claro(regra, motivo):
    dados = carregar("conhecimento")
    dados["regras"]["R99"] = regra
    with pytest.raises(ErroConfiguracao, match=f"conhecimento.toml: R99: .*{re.escape(motivo)}"):
        ler_base(dados, REGRAS)


@pytest.mark.parametrize("frase", ["{2} mal", "{x}", "{", 5])
def test_engano_numa_frase_da_erro_claro(frase):
    dados = carregar("conhecimento")
    dados["frases"]["Falta"] = frase
    with pytest.raises(ErroConfiguracao, match="a frase de Falta"):
        ler_base(dados, REGRAS)


# Os conselhos


def test_no_inicio_so_pede_habitacoes():
    p = parecer(INICIAL)
    assert [(c.grau, c.tipo) for c in p.conselhos] == [(URGENTE, "habitacao")]


def test_com_o_rio_em_perigo_pede_mangal_e_evita_poluir():
    estado = montar([("central_gasoleo", (0, 0))], rio=30.0)
    p = parecer(estado)
    assert facto(URGENTE, "parque", "rio") in p.saber
    assert p.porque(facto(URGENTE, "parque", "rio")).altura == 3
    assert tipos(p, EVITA) == {"industria", "central_gasoleo"}
    assert "reciclagem" in tipos(p, RECOMENDA)


def test_se_e_o_rival_que_polui_nao_culpa_a_tua_cidade():
    p = parecer(montar([], [("central_gasoleo", (19, 0))]))
    assert facto("Prejudica", "d2", "rio") in p.saber
    assert facto("Prejudica", "d1", "rio") not in p.saber
    assert tipos(p, EVITA) == set()
    assert "reciclagem" not in tipos(p, RECOMENDA)  # esse conselho é para o rival
    assert facto(RECOMENDA, "parque", "rio") in p.saber
    assert p.dizer(facto("Prejudica", "d2", "rio")) == "a cidade do rival está a prejudicar o rio"


def test_com_pouca_agua_e_rio_degradado_o_mangal_tambem_ajuda():
    p = parecer(montar([("habitacao", H)], rio=40.0))
    assert "R5" in [r.regra.id for r in p.saber.provas[facto(RECOMENDA, "parque", "rio")]]
    assert "eta" in tipos(p, URGENTE)


@pytest.mark.parametrize(("saldo", "tipo"), [(500, "parque_solar"), (100, "central_gasoleo")])
def test_a_energia_recomendada_depende_do_dinheiro(saldo, tipo):
    estado = montar([("habitacao", H)])
    estado = replace(estado, cidades=(replace(estado.cidades[0], saldo=saldo), estado.cidades[1]))
    p = parecer(estado)
    assert {"parque_solar", "central_gasoleo"} & tipos(p, URGENTE) == {tipo}


def test_urgente_e_caro_da_o_conselho_de_poupar():
    estado = habitada(DOENTE)
    pobre = replace(estado.cidades[0], saldo=60)
    p = parecer(replace(estado, cidades=(pobre, estado.cidades[1])))
    assert "clinica" in tipos(p, POUPA)
    assert p.porque(facto(POUPA, "clinica", "d1")).altura == 4


def test_a_perder_dinheiro_e_sem_emprego_o_comercio_e_urgente():
    # Sem vagas nas estações de água, os impostos não pagam a manutenção de oito.
    estado = habitada([("habitacao", H), *(("eta", (0, y)) for y in range(8))])
    p = parecer(replace(estado, regras=_com(estado.regras, "eta", empregos=0)))
    assert "R21" in p.saber.regras_usadas
    assert "comercio" in tipos(p, URGENTE)


def _com(regras: Regras, tipo: str, **campos) -> Regras:
    edificios = regras.dados["edificios"]
    return Regras(regras.dados | {"edificios": edificios | {tipo: edificios[tipo] | campos}})


@pytest.mark.parametrize("semente", range(12))
def test_em_partidas_ao_acaso_os_conselhos_fazem_sentido(semente):
    for estado in _partida(semente):
        if estado.jogador == 1:
            continue
        for jogador in (0, 1):
            p = parecer(estado, jogador)
            construir = tipos(p, URGENTE) | tipos(p, RECOMENDA)
            assert not construir & tipos(p, EVITA), "constrói e evita o mesmo"
            assert tipos(p, POUPA) <= tipos(p, URGENTE)
            assert not tipos(p, URGENTE) & tipos(p, RECOMENDA)
            assert all(c.grau in CONSELHOS and c.tipo in REGRAS.edificios for c in p.conselhos)
            # A cada recurso em falta responde pelo menos um conselho.
            d = f"d{jogador + 1}"
            for recurso, ajuda in (
                ("energia", {"parque_solar", "central_gasoleo"}),
                ("agua", {"eta"}),
                ("emprego", {"comercio", "industria"}),
            ):
                if facto("Defice", recurso, d) in p.percebidos:
                    assert construir & ajuda, recurso


def test_as_explicacoes_acabam_sempre_em_factos_percebidos():
    estado = habitada(ORDEM[:9], espelhar(ORDEM[:9]), turno=9)
    p = parecer(estado)

    def ver(porque):
        assert (porque.facto in p.percebidos) == (porque.regra is None)
        assert "{" not in porque.frase and "um um" not in porque.frase
        for ramo in porque.ramos:
            ver(ramo)

    assert p.conselhos
    for conselho in p.conselhos:
        for f in conselho.factos:
            ver(p.porque(f))


def test_o_parecer_do_rival_e_o_espelho_do_teu():
    estado = habitada(ORDEM[:9], espelhar(ORDEM[:9]), turno=9)
    meu, dele = parecer(estado, 0), parecer(estado, 1)
    assert [(c.grau, c.tipo, len(c.factos)) for c in meu.conselhos] == [
        (c.grau, c.tipo, len(c.factos)) for c in dele.conselhos
    ]
    assert meu.nome("d1") == dele.nome("d2") == "a tua cidade"


@pytest.mark.parametrize("semente", range(10))
def test_a_demonstracao_da_defesa(semente):
    """Os passos de docs/DECISOES.md, secção 11.11. Não dependem do sorteio do rival."""

    def jogar_com(mudar) -> Parecer:
        dados = carregar("conhecimento")
        mudar(dados["regras"])
        sessao = Sessao(REGRAS, semente, atraso_rival_ms=1)
        sessao.base = ler_base(dados, REGRAS)
        for tipo, casa in (("industria", (4, 5)), ("habitacao", (6, 5))):
            sessao.escolher(tipo)
            sessao.clicar_casa(casa)
            sessao.passar_tempo(1)
        return sessao.parecer

    clinica = facto(URGENTE, "clinica", (6, 5))
    normal = jogar_com(lambda regras: None)
    assert regras_ate_ao_fundo(normal.porque(clinica)) == ["R3", "R2", "R1"]
    assert "parque" in tipos(normal, RECOMENDA)

    sem_r1 = jogar_com(lambda regras: regras.pop("R1"))
    assert clinica not in sem_r1.saber
    assert "clinica" in tipos(sem_r1, RECOMENDA)  # porque lá vive um idoso

    com_r40 = jogar_com(lambda regras: regras.update(R40="RiscoSaude(h) => Urgente(parque, h)"))
    assert "parque" in tipos(com_r40, URGENTE)


def test_primeiro_o_que_afecta_a_cidade_toda():
    urgentes = [c for c in parecer(habitada(DOENTE)).conselhos if c.grau == URGENTE]
    assert [c.tipo for c in urgentes] == ["parque_solar", "eta", "clinica"]


# Melhorias e dinheiro


def _pedidos(estado, grau):
    return {
        c.tipo for c in aconselhar(estado, 0, carregar_base(REGRAS)).conselhos if c.grau == grau
    }


def test_pede_a_melhoria_de_quem_da_o_que_falta():
    casas = [("habitacao", casa) for casa in ((6, 5), (6, 7), (5, 7), (4, 5))]
    sem_gente = habitada([*casas, ("eta", (4, 7)), ("parque_solar", (2, 5))], turno=12)
    assert _pedidos(sem_gente, "Melhora") == {"habitacao"}  # faltam lugares, e um prédio dá mais 3
    com_ela = replace(sem_gente, edificios={
        c: replace(e, melhorado=True) for c, e in sem_gente.edificios.items()
    })  # fmt: skip
    assert _pedidos(com_ela, "Melhora") == set()  # já não há nada por melhorar


def test_so_pede_industria_com_pouco_dinheiro_e_quem_la_trabalhe():
    cidade = [
        ("habitacao", (6, 5)),
        ("habitacao", (6, 7)),
        ("comercio", (4, 5)),
        ("comercio", (4, 7)),
    ]
    pobre = habitada(cidade, turno=6)
    rica = replace(pobre, cidades=tuple(replace(c, saldo=2000) for c in pobre.cidades))
    assert "industria" in _pedidos(pobre, "Recomenda")
    assert "industria" not in _pedidos(rica, "Recomenda")
    assert "industria" not in _pedidos(INICIAL, "Recomenda")
