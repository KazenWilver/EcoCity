from collections import Counter
from dataclasses import astuple

import pytest

from ecocity.agentes.aleatorio import Aleatorio
from ecocity.agentes.cidadao import bairros
from ecocity.nucleo.accoes import Construir, Melhorar, Poupar
from ecocity.nucleo.estado import Estado
from ecocity.nucleo.indicadores import ids, indicadores
from ecocity.nucleo.mapa import Casa
from ecocity.nucleo.partida import jogar
from testes.fabrica import REGRAS


def _partida(semente: int) -> list[Estado]:
    return list(jogar(REGRAS, (Aleatorio(f"{semente}-a"), Aleatorio(f"{semente}-b"))))


def _alcancadas(estado: Estado) -> set[Casa]:
    por_ver, vistas = [next(iter(estado.estradas))], set()
    while por_ver:
        casa = por_ver.pop()
        if casa not in vistas:
            vistas.add(casa)
            por_ver += [v for v in REGRAS.mapa.vizinhas(casa) if v in estado.estradas]
    return vistas


def _verificar_moradores(estado: Estado, jogador: int) -> None:
    cidade, bairro = estado.cidades[jogador], bairros(estado, jogador)
    por_habitacao = Counter(c.habitacao for c in cidade.moradores)
    assert all(n <= bairro.lugares[casa] for casa, n in por_habitacao.items())
    numeros = [c.numero for c in cidade.moradores]
    assert numeros == sorted(set(numeros))
    assert len(numeros) + cidade.sairam <= bairro.contas.procura_habitacao
    assert all(0 <= c.satisfacao <= 1 for c in cidade.moradores)
    assert min(bairro.vagas.values(), default=0) >= 0
    for decisao in bairro.decisoes:
        assert 0 <= decisao.escolhida.utilidade <= 1
        assert all(o.utilidade <= decisao.escolhida.utilidade for o in decisao.opcoes)


@pytest.mark.parametrize("inicio", [0, 250, 500, 750])
def test_1000_partidas_aleatorias_acabam_com_valores_validos(inicio):
    """Quatro blocos de 250, para poderem correr em processos separados."""
    for semente in range(inicio, inicio + 250):
        final = _partida(semente)[-1]
        assert final.resultado
        assert final.turno <= REGRAS.turnos
        for jogador in (0, 1):
            notas = astuple(indicadores(final, jogador))
            assert all(0 <= n <= 100 for n in (*notas, ids(final, jogador), final.rio))


@pytest.mark.parametrize("semente", range(20))
def test_em_cada_momento_a_cidade_e_coerente(semente):
    for estado in _partida(semente):
        assert _alcancadas(estado) == estado.estradas  # rede toda ligada
        assert not estado.estradas & estado.edificios.keys()
        for casa, edificio in estado.edificios.items():
            assert REGRAS.mapa.pode_construir(edificio.dono, casa)
            assert any(v in estado.estradas for v in REGRAS.mapa.vizinhas(casa))
        for jogador in (0, 1):
            assert all(0 <= n <= 100 for n in astuple(indicadores(estado, jogador)))
            _verificar_moradores(estado, jogador)


def test_a_mesma_semente_da_a_mesma_partida():
    assert _partida(7) == _partida(7)
    assert _partida(7)[-1] != _partida(8)[-1]


# Os edifícios da cidade de referência da secção 3.3 do plano, todos no seu sítio.
ORDEM = [
    ("parque", (4, 4)), ("habitacao", (4, 5)), ("habitacao", (5, 7)), ("industria", (0, 6)),
    ("parque_solar", (1, 7)), ("habitacao", (6, 5)), ("central_gasoleo", (0, 7)),
    ("habitacao", (3, 5)), ("comercio", (7, 5)), ("habitacao", (4, 7)), ("comercio", (7, 7)),
    ("eta", (8, 7)), ("parque", (4, 8)), ("habitacao", (6, 7)), ("clinica", (6, 8)),
    ("reciclagem", (2, 5)), ("paragem", (4, 3)), ("eta", (8, 5)), ("escola", (6, 4)),
    ("parque_solar", (1, 5)),
]  # fmt: skip


# A melhor ordem que se encontrou com o dinheiro que há: sem tipo, é uma melhoria.
JOGADAS = [
    ("industria", (0, 6)), ("parque_solar", (1, 5)), ("habitacao", (6, 5)), ("habitacao", (4, 5)),
    ("habitacao", (5, 7)), ("parque", (4, 4)), ("habitacao", (3, 5)), (None, (6, 5)),
    ("escola", (6, 4)), ("habitacao", (4, 7)), ("paragem", (4, 3)), (None, (3, 5)),
    ("clinica", (6, 8)), (None, (5, 7)), (None, (4, 3)), ("parque_solar", (1, 7)),
    ("eta", (8, 5)), (None, (4, 4)), (None, (1, 7)), ("eta", (8, 7)),
]  # fmt: skip


class _SegueOrdem:
    def __init__(self):
        self.falta = list(JOGADAS)

    def escolher(self, estado):
        tipo, casa = self.falta.pop(0)
        return Construir(tipo, casa) if tipo else Melhorar(casa)


class _Poupa:
    def escolher(self, estado):
        return Poupar()


def test_cidade_de_referencia_completa_se_em_20_turnos():
    *_, final = jogar(REGRAS, (_SegueOrdem(), _Poupa()))
    assert len(final.edificios) == 14
    assert sum(e.melhorado for e in final.edificios.values()) == 6
    assert (final.resultado.motivo, final.resultado.vencedor) == ("Fim dos turnos", 0)
    assert (len(final.cidades[0].moradores), final.cidades[0].sairam) == (29, 0)
    assert ids(final, 0) == pytest.approx(91.4, abs=0.05)
