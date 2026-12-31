from dataclasses import replace
from time import perf_counter

from ecocity.agentes.cidadao import Bairros, Destino, Percepcao, bairros, decidir
from ecocity.agentes.populacao import viver_dia
from ecocity.nucleo.accoes import Construir, Demolir, Poupar, aplicar_accao
from ecocity.nucleo.simulacao import viver_turno
from ecocity.nucleo.trajectos import Rede
from testes.fabrica import INICIAL, REGRAS, espelhar, habitada
from testes.test_partida import ORDEM

BAIRRO = [
    ("habitacao", (6, 5)),
    ("comercio", (7, 5)),
    ("escola", (7, 7)),
    ("clinica", (6, 7)),
    ("parque", (5, 5)),
    ("eta", (8, 5)),
    ("parque_solar", (2, 7)),
]
SO_HABITACAO = [("habitacao", (6, 5))]


def por_perfil(estado, jogador=0):
    """Decisão do primeiro morador de cada perfil."""
    pares = zip(estado.cidades[jogador].moradores, bairros(estado, jogador).decisoes, strict=True)
    return {c.perfil: d for c, d in reversed(list(pares))}


def utilidades(estado):
    return {p: d.escolhida.utilidade for p, d in por_perfil(estado).items()}


def com_satisfacao(estado, satisfacao, turnos_mal=0):
    cidade = estado.cidades[0]
    moradores = tuple(
        replace(c, satisfacao=satisfacao, turnos_mal=turnos_mal) for c in cidade.moradores
    )
    return replace(estado, cidades=(replace(cidade, moradores=moradores), estado.cidades[1]))


# Decisão


def test_exemplo_da_utilidade_em_decisoes():
    destinos = (
        Destino("emprego", (0, 0), (), 10, 1 - 10 / 24),
        Destino("parque", (1, 0), (), 4, 1 - 4 / 24),
    )
    percepcao = Percepcao(ar_verde=0.8, servicos=1 / 3, agua_luz=1.0, destinos=destinos)
    decisao = decidir(REGRAS.perfis["trabalhador"], percepcao)
    assert [round(100 * o.utilidade) for o in decisao.opcoes] == [26, 79, 34]
    assert decisao.escolhida.trabalha


def test_uma_habitacao_cheia_tem_os_quatro_perfis():
    moradores = habitada(SO_HABITACAO).cidades[0].moradores
    assert {c.perfil for c in moradores} == set(REGRAS.perfis)


def test_a_mesma_cidade_da_satisfacoes_diferentes_a_perfis_diferentes():
    sem_escola = [par for par in BAIRRO if par[0] != "escola"]
    valores = utilidades(habitada(sem_escola))
    assert len({round(v, 3) for v in valores.values()}) == 4


def test_cada_perfil_escolhe_o_que_lhe_interessa():
    actividades = {
        p: d.escolhida.destino.actividade for p, d in por_perfil(habitada(BAIRRO)).items()
    }
    assert actividades == {
        "trabalhador": "emprego",
        "familia": "emprego",
        "estudante": "escola",
        "idoso": "clinica",
    }


def test_retirar_a_clinica_pesa_mais_ao_idoso_do_que_ao_trabalhador():
    com = habitada(BAIRRO)
    sem = aplicar_accao(com, Demolir((6, 7)))
    antes, depois = utilidades(com), utilidades(sem)
    perda = {p: antes[p] - depois[p] for p in antes}
    assert perda["idoso"] > 2 * perda["trabalhador"] > 0
    # O mesmo se vê na satisfação, depois de viver um turno.
    satisfacao = [
        {c.perfil: c.satisfacao for c in viver_dia(e, 0).cidades[0].moradores} for e in (com, sem)
    ]
    queda = {p: satisfacao[0][p] - satisfacao[1][p] for p in antes}
    assert queda["idoso"] > 2 * queda["trabalhador"] > 0


def test_destino_perto_pode_valer_mais_do_que_o_preferido():
    # O idoso prefere a clínica, mas esta fica no outro canto do distrito.
    longe = habitada([("habitacao", (7, 5)), ("clinica", (0, 0)), ("parque", (7, 7))])
    assert por_perfil(longe)["idoso"].escolhida.destino.actividade == "parque"


def test_sem_destinos_fica_em_casa():
    for decisao in bairros(habitada(SO_HABITACAO), 0).decisoes:
        assert decisao.escolhida.destino is None
        assert decisao.escolhida.notas["trajecto"] == 0


def test_quem_chegou_primeiro_fica_com_a_vaga():
    # O parque solar só tem um emprego.
    estado = habitada([("habitacao", (6, 5)), ("parque_solar", (7, 5))])
    assert [d.escolhida.trabalha for d in bairros(estado, 0).decisoes] == [
        True,
        False,
        False,
        False,
    ]
    assert set(bairros(estado, 0).vagas.values()) == {0}


def test_o_cidadao_nao_percebe_o_saldo_nem_a_cidade_do_rival():
    estado = habitada(BAIRRO)
    outro = habitada(BAIRRO, [("escola", (18, 1))], cidades=estado.cidades)
    cidade = replace(estado.cidades[0], saldo=-500)
    outro = replace(outro, cidades=(cidade, outro.cidades[1]))
    percepcoes = [[d.percepcao for d in bairros(e, 0).decisoes] for e in (estado, outro)]
    assert percepcoes[0] == percepcoes[1]


# Memória, mudança e saída


def test_exemplo_da_memoria_em_decisoes(monkeypatch):
    """Chega com 60 e a utilidade é sempre 20: sai no quinto turno."""
    estado = com_satisfacao(habitada(SO_HABITACAO), 0.6)
    original = Bairros.decidir

    def sempre_20(self, *args):
        decisao = original(self, *args)
        return decisao._replace(escolhida=decisao.escolhida._replace(utilidade=0.2))

    monkeypatch.setattr(Bairros, "decidir", sempre_20)
    historia = []
    for _ in range(4):
        estado = viver_dia(estado, 0)
        morador = estado.cidades[0].moradores[0]
        historia.append((round(100 * morador.satisfacao, 1), morador.turnos_mal))
    assert historia == [(40, 0), (30, 0), (25, 1), (22.5, 2)]
    depois = viver_dia(estado, 0).cidades[0]
    assert (depois.moradores, depois.sairam) == ((), 4)


def test_um_turno_bom_apaga_os_maus():
    estado = com_satisfacao(habitada(BAIRRO), 0.29, turnos_mal=2)
    assert {c.turnos_mal for c in viver_dia(estado, 0).cidades[0].moradores} == {0}


# Uma habitação junto a uma central e outra num sítio limpo, com um parque.
SUJA, LIMPA = (0, 3), (6, 5)
DUAS = [("habitacao", SUJA), ("central_gasoleo", (0, 2)), ("central_gasoleo", (0, 4))]
DUAS += [("industria", (1, 2))]


def descontentes(extra):
    """Quatro pessoas na habitação suja, no fim da paciência."""
    antes = com_satisfacao(habitada(DUAS), 0.0, turnos_mal=2)
    return habitada([*DUAS, *extra], cidades=antes.cidades, turno=0)


def test_descontente_muda_para_uma_habitacao_melhor():
    estado = descontentes([("habitacao", LIMPA), ("parque", (7, 5))])
    depois = viver_dia(estado, 0).cidades[0]
    idoso = next(c for c in depois.moradores if c.perfil == "idoso")
    assert idoso.habitacao == LIMPA
    assert idoso.turnos_mal == 0


def test_descontente_sai_se_nao_houver_melhor():
    depois = viver_dia(descontentes([]), 0).cidades[0]
    assert depois.sairam > 0
    assert "idoso" not in {c.perfil for c in depois.moradores}


def test_quem_sai_nao_e_substituido():
    estado = habitada(SO_HABITACAO, turno=1)  # procura 5, quatro lugares
    cidade = replace(estado.cidades[0], moradores=estado.cidades[0].moradores[:1], sairam=3)
    depois = viver_turno(replace(estado, cidades=(cidade, estado.cidades[1])))
    # No turno 2 a procura é 7 e já vieram 4: só chegam 3, com números novos.
    assert [c.numero for c in depois.cidades[0].moradores] == [1, 5, 6, 7]


def test_habitacao_nova_enche_se_logo():
    depois = aplicar_accao(INICIAL, Construir("habitacao", (6, 5)))
    assert len(depois.cidades[0].moradores) == 4
    assert depois.cidades[1].moradores == ()


def test_demolir_habitacao_muda_quem_couber_e_o_resto_sai():
    estado = habitada([("habitacao", (6, 5)), ("habitacao", (5, 5))], turno=2)  # 7 moradores
    ocupadas = {c.habitacao for c in estado.cidades[0].moradores}
    assert ocupadas == {(6, 5), (5, 5)}
    depois = aplicar_accao(estado, Demolir((6, 5))).cidades[0]
    assert {c.habitacao for c in depois.moradores} == {(5, 5)}
    assert (len(depois.moradores), depois.sairam) == (4, 3)


# Garantias


def test_os_dois_lados_do_rio_decidem_da_mesma_forma():
    estado = habitada(BAIRRO, espelhar(BAIRRO))
    a, b = (
        [
            (d.escolhida.utilidade, d.escolhida.destino and d.escolhida.destino.actividade)
            for d in bairros(estado, j).decisoes
        ]
        for j in (0, 1)
    )
    assert a == b


def test_as_contas_guardadas_nao_passam_para_o_estado_seguinte():
    estado = habitada(BAIRRO)
    bairros(estado, 0)
    novo = aplicar_accao(estado, Poupar())
    assert estado.memo and not novo.memo


def test_um_turno_com_48_cidadaos_demora_menos_de_200_ms():
    lados = [(t, c) for t, c in ORDEM]
    cheia = habitada(lados, espelhar(lados), turno=20)
    assert sum(len(c.moradores) for c in cheia.cidades) == 48
    tempos = []
    for _ in range(3):
        Rede._procurar.cache_clear()  # o pior caso: nenhum caminho já calculado
        estado = replace(cheia, turno=19)
        inicio = perf_counter()
        viver_turno(estado)
        tempos.append(1000 * (perf_counter() - inicio))
    assert min(tempos) < 200
