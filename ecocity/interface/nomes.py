"""Como o ecrã chama às coisas: áreas, objectivos, moradores e cidades."""

from dataclasses import dataclass

from ecocity.agentes.presidentes import AGENTES
from ecocity.nucleo.niveis import IDS, PIOR, RIO

AREAS = {
    "habitacao": "Habitação",
    "transportes": "Transportes",
    "agua": "Água",
    "energia": "Energia",
    "espacos_verdes": "Espaços verdes",
    "qualidade_vida": "Qualidade de vida",
}

# O que um objectivo pode pedir, além de um indicador.
METAS = AREAS | {RIO: "Rio", IDS: "IDS", PIOR: "Pior área"}

NOMES = (
    "Kiala", "Nzinga", "Mateus", "Domingas", "Yuri", "Weza", "Paulino", "Lukeny",
    "Teresa", "Kiluanji", "Ana", "Ndalu", "Isabel", "Mbemba", "Celeste", "Zola",
    "Adão", "Muana", "Rosa", "Njinga", "Tomás", "Luena", "Eva", "Kalunga",
    "Joana", "Samba", "Filipe", "Makiesse",
)  # fmt: skip


@dataclass(frozen=True)
class Nomes:
    """Como o ecrã chama às duas cidades."""

    titulos: tuple[str, str]
    curtos: tuple[str, str]
    distritos: tuple[str, str]
    na_frase: tuple[str, str]
    outro: str = "o rival"


CONTRA_O_RIVAL = Nomes(
    titulos=("A tua cidade", "Rival"),
    curtos=("Tu", "Rival"),
    distritos=("O teu distrito", "Distrito do rival"),
    na_frase=("a tua cidade", "a cidade do rival"),
)

EM_EQUIPA = Nomes(
    titulos=("A tua cidade", "Parceiro"),
    curtos=("Tu", "Parc."),
    distritos=("O teu distrito", "Distrito do parceiro"),
    na_frase=("a tua cidade", "a cidade do parceiro"),
    outro="o parceiro",
)


def nomes_da_demonstracao(agentes: tuple[str, str]) -> Nomes:
    titulos = tuple(f"Cidade {j}: {AGENTES[a][0]}" for j, a in enumerate(agentes, 1))
    return Nomes(titulos, ("Cid. 1", "Cid. 2"), titulos, ("a cidade 1", "a cidade 2"))
