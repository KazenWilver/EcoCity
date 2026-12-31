"""Factos, variáveis e unificação. Não conhece o jogo."""

import re
from collections.abc import Hashable
from dataclasses import dataclass


class ErroLogica(ValueError):
    """O texto de um facto ou de uma regra está mal escrito."""


@dataclass(frozen=True)
class Variavel:
    nome: str

    def __str__(self) -> str:
        return self.nome


Termo = Variavel | Hashable  # tudo o que não é uma variável é um nome fixo
Trocas = dict[Variavel, Termo]


@dataclass(frozen=True)
class Atomo:
    """Um predicado com os seus argumentos. Sem variáveis, é um facto."""

    predicado: str
    termos: tuple[Termo, ...]

    @property
    def variaveis(self) -> set[Variavel]:
        return {t for t in self.termos if isinstance(t, Variavel)}

    def __str__(self) -> str:
        return f"{self.predicado}({', '.join(map(str, self.termos))})"


def facto(predicado: str, *termos: Termo) -> Atomo:
    return Atomo(predicado, termos)


_FORMA = re.compile(r"\s*([^\W\d_]\w*)\s*\(([^()]*)\)\s*")


def ler_atomo(texto: str) -> Atomo:
    """``Falta(clinica, h)``. Uma só letra minúscula é uma variável."""
    forma = _FORMA.fullmatch(texto)
    if not forma or not forma[1][0].isupper():
        raise ErroLogica(f"{texto.strip()!r} não tem a forma Predicado(a, b)")
    nomes = [nome.strip() for nome in forma[2].split(",")]
    if not all(re.fullmatch(r"\w+", nome) for nome in nomes):
        raise ErroLogica(f"{texto.strip()!r} tem um argumento vazio ou com símbolos")
    return Atomo(forma[1], tuple(Variavel(n) if len(n) == 1 and n.islower() else n for n in nomes))


def _valor(termo: Termo, trocas: Trocas) -> Termo:
    """Segue as trocas até ao fim: se ``x = y`` e ``y = 3``, o valor de ``x`` é 3."""
    while isinstance(termo, Variavel) and termo in trocas:
        termo = trocas[termo]
    return termo


def unificar(a: Atomo, b: Atomo, trocas: Trocas | None = None) -> Trocas | None:
    """As trocas de variáveis que tornam os dois iguais, ou ``None`` se não houver.

    Respeita as ``trocas`` já feitas e devolve um dicionário novo.
    """
    if a.predicado != b.predicado or len(a.termos) != len(b.termos):
        return None
    trocas = dict(trocas or {})
    for x, y in zip(a.termos, b.termos, strict=True):
        x, y = _valor(x, trocas), _valor(y, trocas)
        if x == y:
            continue
        if isinstance(x, Variavel):
            trocas[x] = y
        elif isinstance(y, Variavel):
            trocas[y] = x
        else:
            return None
    return trocas


def substituir(atomo: Atomo, trocas: Trocas) -> Atomo:
    return Atomo(atomo.predicado, tuple(_valor(t, trocas) for t in atomo.termos))
