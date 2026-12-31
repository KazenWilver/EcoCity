"""O que é um CSP: variáveis, domínios e restrições. Não conhece o jogo."""

from collections.abc import Callable, Hashable
from dataclasses import dataclass
from functools import cached_property

Variavel = Hashable
Atribuicao = dict[Variavel, Hashable]
Dominios = dict[Variavel, tuple]


@dataclass(frozen=True)
class Restricao:
    """``possivel`` recebe valores para uma parte das variáveis do escopo.

    Só responde ``False`` quando já não há maneira de cumprir a restrição, sejam
    quais forem os valores que faltam. Com todas atribuídas, diz se está cumprida.
    """

    nome: str
    escopo: tuple[Variavel, ...]
    possivel: Callable[[Atribuicao], bool]


def binaria(
    nome: str, a: Variavel, b: Variavel, permite: Callable[[Hashable, Hashable], bool]
) -> Restricao:
    """Liga duas variáveis. ``permite(valor de a, valor de b)`` é a relação."""

    def possivel(atribuicao: Atribuicao) -> bool:
        if a not in atribuicao or b not in atribuicao:
            return True
        return permite(atribuicao[a], atribuicao[b])

    return Restricao(nome, (a, b), possivel)


@dataclass(frozen=True)
class Problema:
    """As restrições unárias não aparecem aqui: já vêm aplicadas nos domínios."""

    dominios: Dominios
    restricoes: tuple[Restricao, ...]

    @cached_property
    def restricoes_de(self) -> dict[Variavel, list[Restricao]]:
        return {v: [r for r in self.restricoes if v in r.escopo] for v in self.dominios}

    def violadas(self, atribuicao: Atribuicao) -> list[Restricao]:
        return [r for r in self.restricoes if not r.possivel(atribuicao)]
