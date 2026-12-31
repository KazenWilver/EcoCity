"""Pesquisa com retrocesso (*backtracking*) para qualquer CSP."""

from dataclasses import dataclass, field
from math import inf
from time import perf_counter

from ecocity.csp.problema import Atribuicao, Dominios, Problema


@dataclass(frozen=True)
class Resposta:
    """O que o resolvedor encontrou e o trabalho que teve.

    Sem solução e com ``desistiu`` falso, está provado que não existe nenhuma.
    """

    solucao: Atribuicao | None
    desistiu: bool  # chegou ao limite de nós
    nos: int  # valores experimentados
    retrocessos: int  # vezes que uma variável ficou sem valores e se voltou atrás
    tempo_ms: float = field(compare=False)


class _Procura:
    def __init__(self, problema: Problema, max_nos: float):
        self.problema = problema
        self.max_nos = max_nos
        self.nos = self.retrocessos = 0
        self.desistiu = False

    def procurar(self, atribuicao: Atribuicao, dominios: Dominios) -> Atribuicao | None:
        if len(atribuicao) == len(dominios):
            return atribuicao
        variavel = next(v for v in dominios if v not in atribuicao)
        for valor in dominios[variavel]:
            if self.nos >= self.max_nos:
                self.desistiu = True
                return None
            self.nos += 1
            nova = atribuicao | {variavel: valor}
            if all(r.possivel(nova) for r in self.problema.restricoes_de[variavel]):
                solucao = self.procurar(nova, dominios)
                if solucao is not None or self.desistiu:
                    return solucao
        self.retrocessos += bool(atribuicao)  # na primeira variável não há para onde voltar
        return None


def resolver(problema: Problema, max_nos: float = inf) -> Resposta:
    """Devolve a primeira solução, pela ordem dos domínios."""
    comeco = perf_counter()
    procura = _Procura(problema, max_nos)
    solucao = procura.procurar({}, problema.dominios)
    tempo = 1000 * (perf_counter() - comeco)
    return Resposta(solucao, procura.desistiu, procura.nos, procura.retrocessos, tempo)
