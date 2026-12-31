"""O que se escolhe no início e o andamento de uma demonstração. Não usa Pygame."""

from dataclasses import dataclass, field

from ecocity.agentes.presidentes import AGENTES
from ecocity.configuracao import carregar
from ecocity.interface import livre

MAX_SEMENTE = 999_999


@dataclass
class Escolhas:
    """O que está marcado na janela inicial."""

    semente: int
    rival: str = "minimax"
    tamanho: str = "normal"
    tamanhos: tuple[str, ...] = ("normal",)
    turnos: int = 20
    dificuldade: str = livre.ADAPTATIVA
    tempo: str = livre.VARIAVEL
    separador: str = "niveis"  # ou "livre" ou "demo"
    nivel: int = 0  # a posição na lista
    quantos_niveis: int = 1
    agentes: list[str] = field(default_factory=lambda: ["minimax", "utilidade"])

    def rodar_agente(self, cidade: int, passo: int) -> None:
        """O agente anterior ou o seguinte, em círculo."""
        ids = list(AGENTES)
        self.agentes[cidade] = ids[(ids.index(self.agentes[cidade]) + passo) % len(ids)]

    def rodar_rival(self, passo: int) -> None:
        ids = list(AGENTES)
        self.rival = ids[(ids.index(self.rival) + passo) % len(ids)]

    def rodar(self, nome: str, passo: int) -> None:
        """Uma das escolhas do jogo livre: ``tamanho``, ``turnos``, ``dificuldade`` ou ``tempo``."""
        ids = {
            "tamanho": self.tamanhos,
            "turnos": livre.TURNOS,
            "dificuldade": tuple(livre.DIFICULDADES),
            "tempo": tuple(livre.TEMPOS),
        }[nome]
        setattr(self, nome, ids[(ids.index(getattr(self, nome)) + passo) % len(ids)])

    @property
    def jogo(self) -> livre.JogoLivre:
        return livre.JogoLivre(self.tamanho, self.turnos, self.dificuldade, self.tempo)

    def somar_semente(self, passo: int) -> None:
        self.semente = (self.semente + passo) % (MAX_SEMENTE + 1)

    def escrever_algarismo(self, algarismo: int) -> None:
        """Como numa calculadora: o algarismo novo entra pela direita."""
        self.semente = (10 * self.semente + algarismo) % (MAX_SEMENTE + 1)

    def apagar_algarismo(self) -> None:
        self.semente //= 10


class Demonstracao:
    """Dois agentes a jogar sozinhos, ao ritmo de quem vê."""

    def __init__(self, agentes: tuple[str, str]):
        self.agentes = agentes
        self.velocidades: dict[str, int] = carregar("interface")["demonstracao"]
        self.velocidade = "normal"
        self.em_pausa = False

    @property
    def espera_ms(self) -> int:
        """Tempo entre duas jogadas."""
        return self.velocidades[self.velocidade]
