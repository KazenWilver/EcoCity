"""Conflitos mínimos: pesquisa local. Serve de comparação; o jogo não a usa."""

import random
from dataclasses import dataclass, field
from time import perf_counter

from ecocity.csp.problema import Atribuicao, Problema


@dataclass(frozen=True)
class RespostaLocal:
    """Sem solução, não prova nada: pode apenas não a ter encontrado."""

    solucao: Atribuicao | None
    passos: int  # valores mudados
    tempo_ms: float = field(compare=False)


def conflitos_minimos(problema: Problema, sorteio: random.Random, max_passos: int) -> RespostaLocal:
    """Começa com tudo atribuído ao acaso e corrige uma variável em conflito de cada vez."""
    comeco = perf_counter()

    def responder(solucao: Atribuicao | None, passos: int) -> RespostaLocal:
        return RespostaLocal(solucao, passos, 1000 * (perf_counter() - comeco))

    if not all(problema.dominios.values()):
        return responder(None, 0)
    actual = {v: sorteio.choice(dominio) for v, dominio in problema.dominios.items()}
    for passo in range(max_passos + 1):
        violadas = problema.violadas(actual)
        if not violadas:
            return responder(actual, passo)
        if passo == max_passos:
            break
        variavel = sorteio.choice(sorted({v for r in violadas for v in r.escopo}, key=repr))
        restricoes = problema.restricoes_de[variavel]
        conflitos = {
            valor: sum(not r.possivel(actual | {variavel: valor}) for r in restricoes)
            for valor in problema.dominios[variavel]
        }
        minimo = min(conflitos.values())
        actual[variavel] = sorteio.choice([v for v, n in conflitos.items() if n == minimo])
    return responder(None, max_passos)
