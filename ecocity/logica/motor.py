"""Encadeamento para a frente, com a prova de cada conclusão. Não conhece o jogo."""

import re
from collections import defaultdict
from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass, field

from ecocity.logica.termos import Atomo, ErroLogica, Trocas, ler_atomo, substituir, unificar


@dataclass(frozen=True)
class Regra:
    """Se todas as premissas são verdade, a conclusão também é."""

    id: str
    premissas: tuple[Atomo, ...]
    conclusao: Atomo

    def __post_init__(self):
        # Sem isto, uma regra podia inventar nomes e o motor não tinha garantia de parar.
        soltas = self.conclusao.variaveis - {v for p in self.premissas for v in p.variaveis}
        if soltas:
            nomes = ", ".join(sorted(map(str, soltas)))
            raise ErroLogica(f"{self.id}: {nomes} aparece na conclusão e em nenhuma premissa")

    def __str__(self) -> str:
        return f"{' e '.join(map(str, self.premissas))} => {self.conclusao}"


def ler_regra(id: str, texto: str) -> Regra:
    """``Premissa(x) e Premissa(x, y) => Conclusao(y)``."""
    partes = texto.split("=>")
    if len(partes) != 2:
        raise ErroLogica(f"{id}: falta '=>' entre as premissas e a conclusão, ou há mais de um")
    try:
        premissas = [ler_atomo(p) for p in re.split(r"(?<=\))\s*e\s+", partes[0].strip())]
        return Regra(id, tuple(premissas), ler_atomo(partes[1]))
    except ErroLogica as erro:
        prefixo = "" if str(erro).startswith(f"{id}:") else f"{id}: "
        raise ErroLogica(f"{prefixo}{erro}") from erro


@dataclass(frozen=True)
class Prova:
    """Uma razão para um facto: a regra usada e os factos que cumpriram as premissas."""

    regra: Regra
    premissas: tuple[Atomo, ...]


@dataclass
class Inferencia:
    """Tudo o que se sabe no fim, e porquê."""

    voltas: dict[Atomo, int]  # volta em que o facto nasceu; 0 se foi percebido
    provas: dict[Atomo, list[Prova]] = field(default_factory=dict)  # a mais curta primeiro

    def __contains__(self, facto: Atomo) -> bool:
        return facto in self.voltas

    def prova(self, facto: Atomo) -> Prova | None:
        """A primeira prova encontrada, ou ``None`` se o facto foi percebido.

        Só usa factos de voltas anteriores, por isso seguir as provas acaba sempre.
        """
        return self.provas[facto][0] if self.voltas[facto] else None

    @property
    def conclusoes(self) -> list[Atomo]:
        """Os factos deduzidos, pela ordem em que nasceram."""
        return [f for f, volta in self.voltas.items() if volta]

    @property
    def regras_usadas(self) -> list[str]:
        """Sem repetições, pela ordem em que dispararam."""
        return list(dict.fromkeys(p.regra.id for f in self.conclusoes for p in self.provas[f]))


def _satisfazer(
    premissas: Sequence[Atomo],
    factos: dict[str, list[Atomo]],
    trocas: Trocas,
) -> Iterator[tuple[Trocas, tuple[Atomo, ...]]]:
    """Todas as maneiras de cumprir as premissas, com os factos usados em cada uma."""
    if not premissas:
        yield trocas, ()
        return
    primeira, *resto = premissas
    for facto in factos[primeira.predicado]:
        novas = unificar(primeira, facto, trocas)
        if novas is not None:
            for finais, usados in _satisfazer(resto, factos, novas):
                yield finais, (facto, *usados)


def encadear(factos: Iterable[Atomo], regras: Sequence[Regra]) -> Inferencia:
    """Aplica as regras, volta a volta, até uma volta não dar nada de novo."""
    saber = Inferencia(dict.fromkeys(factos, 0))
    if any(f.variaveis for f in saber.voltas):
        raise ErroLogica("um facto não pode ter variáveis")
    conhecidos: dict[str, list[Atomo]] = defaultdict(list)
    for facto in saber.voltas:
        conhecidos[facto.predicado].append(facto)

    vistas: set[Prova] = set()
    volta, novos = 0, list(saber.voltas)
    while novos:
        volta += 1
        mudaram, novos = {f.predicado for f in novos}, []
        for regra in regras:
            # Uma regra sem premissas novas repetia as provas da volta anterior.
            if mudaram.isdisjoint(p.predicado for p in regra.premissas):
                continue
            for trocas, usados in _satisfazer(regra.premissas, conhecidos, {}):
                prova = Prova(regra, usados)
                if prova in vistas:
                    continue
                vistas.add(prova)
                conclusao = substituir(regra.conclusao, trocas)
                saber.provas.setdefault(conclusao, []).append(prova)
                if conclusao not in saber.voltas:
                    saber.voltas[conclusao] = volta
                    novos.append(conclusao)
        # Só agora: dentro de uma volta, todas as regras vêem os mesmos factos.
        for facto in novos:
            conhecidos[facto.predicado].append(facto)
    return saber
