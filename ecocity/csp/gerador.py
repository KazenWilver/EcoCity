"""O mundo do nível 5: uma cidade herdada, feita à medida do estilo, com solução garantida.

O CSP coloca de uma só vez os edifícios herdados e os que faltam. Os herdados ficam no
mapa; os outros são a prova de que há espaço. Depois joga-se essa solução até ao fim, para
provar que também chegam o dinheiro e os turnos.
"""

from dataclasses import dataclass, replace
from random import Random

from ecocity.agentes.populacao import povoar
from ecocity.csp.plano_urbano import ORCAMENTO, montar, ruas_possiveis
from ecocity.csp.resolvedor import resolver
from ecocity.logica.conhecimento import Base
from ecocity.logica.conselheira import aconselhar
from ecocity.nucleo.accoes import (
    AccaoIlegal,
    Construir,
    Poupar,
    aplicar_accao,
    planear_obra,
)
from ecocity.nucleo.estado import Edificio, Estado, estado_inicial
from ecocity.nucleo.mapa import Casa
from ecocity.nucleo.niveis import Nivel
from ecocity.nucleo.regras import Regras

# Passam 6 a 16 em cada 100 tentativas. Com 60, 3 % das partidas ficavam sem mundo.
MAX_TENTATIVAS = 400
MAX_NOS = 200  # uma tentativa boa usa menos de 40: recomeçar com outro sorteio é mais rápido
DESARRUMO = 5.0  # quanto o sorteio pode afastar um edifício da melhor casa


class SemMundo(Exception):
    """Nenhuma tentativa deu um mundo com solução. Só acontece com um niveis.toml impossível."""


@dataclass(frozen=True)
class Mundo:
    estilo: str
    estado: Estado  # o começo da partida
    solucao: tuple[Construir, ...]  # jogadas da cidade 1 que cumprem o objectivo
    tentativas: int
    nos: int  # do CSP, em todas as tentativas


def _espelhar(estado: Estado, tipos: list[str], casas: list[Casa], ruas) -> Estado:
    """A mesma cidade dos dois lados do rio, para ninguém começar em vantagem."""
    mapa = estado.regras.mapa
    edificios, estradas = {}, set(estado.estradas)
    for tipo, casa in zip(tipos, casas, strict=True):
        edificios[casa] = Edificio(tipo, 0)
        edificios[mapa.espelho(casa)] = Edificio(tipo, 1)
        for rua in ruas[casa]:
            estradas |= {rua, mapa.espelho(rua)}
    novo = replace(estado, edificios=edificios, estradas=frozenset(estradas))
    return povoar(povoar(novo, 0), 1)


def _jogar_solucao(
    estado: Estado, falta: list[tuple[str, Casa]], base: Base
) -> tuple[Estado, tuple[Construir, ...]]:
    """Joga a solução do CSP. A lógica diz a ordem; a cidade 2 só poupa."""
    por_fazer, feitas = [Construir(*par) for par in falta], []
    while estado.resultado is None:
        accao = Poupar()
        if estado.jogador == 0 and por_fazer:
            pedidos = [c.tipo for c in aconselhar(estado, 0, base).a_construir]
            por_fazer.sort(
                key=lambda a: pedidos.index(a.tipo) if a.tipo in pedidos else len(pedidos)
            )
            if accao := next((a for a in por_fazer if _possivel(estado, a, por_fazer)), None):
                por_fazer.remove(accao)
                feitas.append(accao)
        estado = aplicar_accao(estado, accao or Poupar())
    return estado, tuple(feitas)


def _possivel(estado: Estado, accao: Construir, por_fazer: list[Construir]) -> bool:
    """Se há dinheiro e caminho agora, sem a rua ocupar o lugar de outra obra."""
    try:
        obra = planear_obra(estado, accao)
    except AccaoIlegal:
        return False
    return not {a.casa for a in por_fazer}.intersection(obra.estrada)


def gerar_mundo(regras: Regras, nivel: Nivel, estilo: str, base: Base, semente: int) -> Mundo:
    """O primeiro mundo que passa nas duas provas. A mesma semente dá sempre o mesmo.

    ``regras`` já são as do nível.
    """
    receita = nivel.mundos[estilo]
    herda, falta = receita["herda"], receita["falta"]
    acaso = Random(f"mundo-{estilo}-{semente}")
    vazio = replace(estado_inicial(regras), rio=float(receita["rio"]))
    ruas, nos = ruas_possiveis(vazio, 0), 0
    for tentativa in range(1, MAX_TENTATIVAS + 1):
        desvio = {casa: acaso.uniform(0, DESARRUMO) for casa in ruas}
        plano = montar(
            vazio,
            0,
            (*herda, *falta),
            ignorar=(ORCAMENTO,),  # os herdados são oferecidos: o dinheiro prova-se a jogar
            pontos=lambda _, casa, desvio=desvio: -len(ruas[casa]) - desvio[casa],
        )
        # Sem AC-3: com 15 edifícios poupa 2 nós em 17, mas demora 5 vezes mais.
        resposta = resolver(
            plano.problema, mrv=True, forward_checking=True, ac3=False, max_nos=MAX_NOS
        )
        nos += resposta.nos
        if resposta.solucao is None:
            continue
        casas = [resposta.solucao[i] for i in range(len(plano.tipos))]
        # Um parque pode ficar na outra margem, mas não onde calha o reflexo de outro edifício.
        if {regras.mapa.espelho(c) for c in casas[: len(herda)]}.intersection(casas):
            continue
        comeco = _espelhar(vazio, herda, casas[: len(herda)], ruas)
        fim, solucao = _jogar_solucao(
            comeco, list(zip(falta, casas[len(herda) :], strict=True)), base
        )
        if nivel.cumprido(fim, 0):
            return Mundo(estilo, comeco, solucao, tentativa, nos)
    raise SemMundo(f"Nenhum mundo para {estilo} em {MAX_TENTATIVAS} tentativas")


def comecar(
    regras: Regras, nivel: Nivel, estilo: str, base: Base, semente: int, desafio: float
) -> tuple[Estado, Mundo | None]:
    """O começo de uma partida deste nível, com a agenda de eventos já marcada."""
    regras, mundo = nivel.preparar(regras), None
    estado = estado_inicial(regras)
    if nivel.mundos:
        mundo = gerar_mundo(regras, nivel, estilo, base, semente)
        estado = mundo.estado
    return replace(estado, eventos=nivel.agenda(regras, semente, desafio)), mundo
