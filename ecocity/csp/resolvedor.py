"""Pesquisa com retrocesso (*backtracking*) para qualquer CSP, com ajudas que se ligam."""

from dataclasses import dataclass, field
from math import inf
from time import perf_counter

from ecocity.csp.problema import Atribuicao, Dominios, Problema, Variavel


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


def verificar_futuras(
    problema: Problema, atribuicao: Atribuicao, dominios: Dominios, variavel: Variavel
) -> Dominios | None:
    """*Forward checking*: risca, nas variáveis por atribuir, o que ``variavel`` proibiu.

    ``None`` quer dizer que uma delas ficou sem valores.
    """
    dominios = dict(dominios)
    for restricao in problema.restricoes_de[variavel]:
        for outra in restricao.escopo:
            if outra not in atribuicao:
                dominios[outra] = tuple(
                    v for v in dominios[outra] if restricao.possivel(atribuicao | {outra: v})
                )
                if not dominios[outra]:
                    return None
    return dominios


class _Procura:
    def __init__(self, problema: Problema, mrv: bool, forward_checking: bool, max_nos: float):
        self.problema = problema
        self.mrv = mrv
        self.forward_checking = forward_checking
        self.max_nos = max_nos
        self.nos = self.retrocessos = 0
        self.desistiu = False

    def procurar(self, atribuicao: Atribuicao, dominios: Dominios) -> Atribuicao | None:
        if len(atribuicao) == len(dominios):
            return atribuicao
        variavel = self._escolher(atribuicao, dominios)
        for valor in dominios[variavel]:
            if self.nos >= self.max_nos:
                self.desistiu = True
                return None
            self.nos += 1
            nova = atribuicao | {variavel: valor}
            restantes = self._propagar(nova, dominios, variavel)
            if restantes is not None:
                solucao = self.procurar(nova, restantes)
                if solucao is not None or self.desistiu:
                    return solucao
        self.retrocessos += bool(atribuicao)  # na primeira variável não há para onde voltar
        return None

    def _escolher(self, atribuicao: Atribuicao, dominios: Dominios) -> Variavel:
        """MRV: a variável com menos valores. Sem MRV, ou se empatarem, a primeira."""
        livres = [v for v in dominios if v not in atribuicao]
        return min(livres, key=lambda v: len(dominios[v])) if self.mrv else livres[0]

    def _propagar(
        self, atribuicao: Atribuicao, dominios: Dominios, variavel: Variavel
    ) -> Dominios | None:
        """Domínios depois de atribuir ``variavel``, ou ``None`` se já se vê que falha."""
        if not all(r.possivel(atribuicao) for r in self.problema.restricoes_de[variavel]):
            return None
        if self.forward_checking:
            return verificar_futuras(self.problema, atribuicao, dominios, variavel)
        return dominios


def resolver(
    problema: Problema,
    *,
    mrv: bool = True,
    forward_checking: bool = True,
    max_nos: float = inf,
) -> Resposta:
    """Devolve a primeira solução. Sem ajudas, é o *backtracking* simples dos slides."""
    comeco = perf_counter()
    procura = _Procura(problema, mrv, forward_checking, max_nos)
    solucao = procura.procurar({}, problema.dominios)
    tempo = 1000 * (perf_counter() - comeco)
    return Resposta(solucao, procura.desistiu, procura.nos, procura.retrocessos, tempo)
