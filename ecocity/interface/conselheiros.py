"""Quem dá os conselhos: o Willfredy ou a Estefânia. O saber é o mesmo; muda a figura e o nome."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Figura:
    id: str  # também o nome da imagem, em ``sprites/ferramentas``
    nome: str
    artigo: str  # "o" ou "a"

    @property
    def titulo(self) -> str:
        return f"{self.nome}, {self.artigo} conselheir{self.artigo}"

    @property
    def com_artigo(self) -> str:
        return f"{self.artigo} {self.nome}"

    @property
    def a_quem(self) -> str:
        """``ao Willfredy`` ou ``à Estefânia``."""
        return f"{'ao' if self.artigo == 'o' else 'à'} {self.nome}"


WILLFREDY = Figura("willfredy", "Willfredy", "o")
ESTEFANIA = Figura("estefania", "Estefânia", "a")
FIGURAS = {f.id: f for f in (WILLFREDY, ESTEFANIA)}

_actual = WILLFREDY


def escolher(id_: str) -> None:
    global _actual
    _actual = FIGURAS.get(id_, WILLFREDY)


def actual() -> Figura:
    return _actual
