"""Resume uma cidade numa de 216 situações, para as notas caberem numa tabela."""

from bisect import bisect_right
from dataclasses import dataclass
from math import prod

from ecocity.nucleo.ambiente import poluicao_da_cidade
from ecocity.nucleo.balanco import balanco
from ecocity.nucleo.estado import Estado

# As respostas possíveis a cada pergunta. Mudá-las obriga a treinar outra vez.
RESPOSTAS = {
    "dinheiro": ("pouco dinheiro", "algum dinheiro", "muito dinheiro"),
    "energia": ("energia chega", "falta energia"),
    "agua": ("água chega", "falta água"),
    "poluicao": ("não polui", "polui pouco", "polui muito"),
    "habitacao": ("casas chegam", "faltam casas"),
    "fase": ("começo", "meio", "fim"),
}
QUANTAS = prod(map(len, RESPOSTAS.values()))


@dataclass(frozen=True)
class Situacao:
    """A resposta a cada pergunta, pela ordem de ``RESPOSTAS``."""

    respostas: tuple[int, ...]

    @property
    def numero(self) -> int:
        """De 0 a 215. Cada resposta é um algarismo, como num número de base mista."""
        total = 0
        for resposta, opcoes in zip(self.respostas, RESPOSTAS.values(), strict=True):
            total = total * len(opcoes) + resposta
        return total

    @property
    def textos(self) -> tuple[str, ...]:
        opcoes = zip(self.respostas, RESPOSTAS.values(), strict=True)
        return tuple(textos[resposta] for resposta, textos in opcoes)


def resumir(estado: Estado, jogador: int) -> Situacao:
    """A situação de uma cidade. Só usa números que o jogador também vê."""
    regras, contas = estado.regras, balanco(estado, jogador)
    limites = regras["qlearning"]
    emissoes = poluicao_da_cidade(estado, jogador)
    fases = len(RESPOSTAS["fase"])
    return Situacao(
        (
            bisect_right(limites["dinheiro"], estado.cidades[jogador].saldo),
            int(contas.energia_oferta < contas.energia_procura),
            int(contas.agua_oferta < contas.agua_procura),
            bisect_right(limites["poluicao"], emissoes),
            int(contas.lugares < contas.procura_habitacao),
            min(fases - 1, (estado.turno - 1) * fases // regras.turnos),
        )
    )
