"""O tutorial do nível 1: um passo de cada vez. Não usa Pygame.

Cada passo olha para a cidade e não para os cliques. Quem fizer as coisas por outra ordem
salta os passos que já não fazem falta.
"""

from collections.abc import Callable
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ecocity.interface.sessao import Sessao


@dataclass(frozen=True)
class Passo:
    titulo: str
    texto: str
    botao: str | None  # o que se realça no menu
    feito: Callable[["Sessao"], bool]


def _tem(tipo: str, quantos: int = 1) -> Callable[["Sessao"], bool]:
    return lambda sessao: sessao.contar_meus(tipo) >= quantos


def _ha_energia(sessao: "Sessao") -> bool:
    return any(sessao.contar_meus(t) for t in ("parque_solar", "central_gasoleo"))


PASSOS = (
    Passo(
        "Primeiro, uma casa",
        "Sem moradores não há cidade. Carrega em Habitação, em baixo.",
        "habitacao",
        lambda sessao: sessao.escolha == "habitacao" or sessao.contar_meus("habitacao") > 0,
    ),
    Passo(
        "Escolhe o sítio",
        "As casas claras são as que podes usar. Clica numa, perto da avenida: "
        "a rua faz-se sozinha, mas cada casa de rua custa 5 moedas.",
        None,
        _tem("habitacao"),
    ),
    Passo(
        "Luz",
        "As pessoas já chegaram e gastam energia. Constrói um parque solar. "
        "A central a gasóleo é mais barata, mas suja o ar e o rio.",
        "parque_solar",
        _ha_energia,
    ),
    Passo(
        "Água",
        "Constrói uma estação de água. Quanto mais longe da rua, mais pagas de estrada.",
        "eta",
        _tem("eta"),
    ),
    Passo(
        "Trabalho",
        "Quem trabalha paga mais impostos. Um comércio perto das casas dá emprego e lojas.",
        "comercio",
        _tem("comercio"),
    ),
    Passo(
        "Pede ajuda",
        "{Quem} vê a cidade toda e diz o que falta. Carrega na figura, "
        "e depois num conselho para saber porquê.",
        "conselheiro",
        lambda sessao: sessao.conselheiro_usado,
    ),
    Passo(
        "Agora és tu",
        "O objectivo do nível está em cima, à direita. Todos os turnos chega mais gente: "
        "precisas de mais habitações, sempre com luz e água de sobra.",
        None,
        lambda _: False,
    ),
)


class Guia:
    def __init__(self) -> None:
        self.i = 0
        self.fechado = False

    def actualizar(self, sessao: "Sessao") -> None:
        """Avança os passos que a cidade já cumpriu. Nunca volta atrás."""
        while PASSOS[self.i].feito(sessao):
            self.i += 1

    @property
    def passo(self) -> Passo:
        return PASSOS[self.i]
