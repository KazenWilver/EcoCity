"""A ficha de uma decisão: o que cada técnica fez, escrito no momento em que o fez."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from functools import cached_property

from ecocity.aprendizagem.desafio import Forca
from ecocity.aprendizagem.modelo import EstiloPrevisto
from ecocity.aprendizagem.situacao import Situacao
from ecocity.logica.conselheira import Conselho, Parecer
from ecocity.nucleo.accoes import Accao, Construir, Melhorar, Obra, planear_obra
from ecocity.nucleo.estado import Estado
from ecocity.nucleo.mapa import Casa
from ecocity.pesquisa.minimax import Analise


@dataclass(frozen=True)
class PlanoDoRival:
    """O que o CSP respondeu: uma casa para cada um dos próximos edifícios."""

    tipos: tuple[str, ...]
    casas: tuple[Casa, ...]
    retirados: int  # pedidos que não cabiam com os outros
    nos: int
    retrocessos: int


@dataclass(frozen=True)
class Prioridade:
    """O que a tabela do Q-learning disse: a área escolhida e as notas de todas."""

    area: str
    situacao: Situacao
    notas: dict[str, float]
    visitas: dict[str, int]  # quantas vezes experimentou cada área no treino
    possiveis: tuple[str, ...]  # as áreas em que a lógica disse que falta algo

    @property
    def conhecida(self) -> bool:
        """Se o treino passou por esta situação. Senão, a área foi sorteada."""
        return any(self.visitas.values())


@dataclass(frozen=True)
class RegistoDecisao:
    """O Raio-X só lê esta ficha. Um passo a ``None`` é uma técnica que o agente não usou."""

    agente: str
    estado: Estado = field(repr=False)  # a cidade antes da jogada
    accao: Accao
    parecer: Parecer | None = field(default=None, repr=False)
    plano: PlanoDoRival | None = None
    analise: Analise | None = None
    prioridade: Prioridade | None = None  # a área que o Q-learning escolheu
    estilo: EstiloPrevisto | None = None  # o que pensa do adversário
    estilo_usado: bool = False  # se mudou as jogadas que imaginou
    forca: Forca | None = None  # o desafio com que jogou; ``None`` é sem adaptação
    sorteadas: int = 0  # entre quantas acções sorteou; zero se não sorteou
    tempo_ms: float = field(default=0.0, compare=False)

    @property
    def conselho(self) -> Conselho | None:
        """O que a lógica disse deste edifício. ``None`` se nenhuma regra o pedia."""
        match self.accao:
            case Construir(tipo, _):
                pedidos = self.parecer.a_construir if self.parecer else ()
            case Melhorar(casa):
                tipo = self.estado.edificios[casa].tipo
                pedidos = self.parecer.a_melhorar if self.parecer else ()
            case _:
                return None
        return next((c for c in pedidos if c.tipo == tipo), None)

    @property
    def segue_o_plano(self) -> bool:
        """Se construiu na casa que o CSP deu a este edifício."""
        if self.plano is None or not isinstance(self.accao, Construir):
            return False
        pares = zip(self.plano.tipos, self.plano.casas, strict=True)
        return (self.accao.tipo, self.accao.casa) in pares

    @cached_property
    def obra(self) -> Obra | None:
        """A estrada que o A* escolheu: a mesma conta que o jogo faz para a construir."""
        if not isinstance(self.accao, Construir):
            return None
        return planear_obra(self.estado, self.accao)


class Agente(ABC):
    """Um presidente que sabe dizer como decidiu."""

    @abstractmethod
    def decidir(self, estado: Estado) -> RegistoDecisao: ...

    def observar(self, antes: Estado, accao: Accao, depois: Estado) -> None:  # noqa: B027
        """Vê uma jogada de qualquer das cidades. A maior parte dos agentes não tem memória."""

    def escolher(self, estado: Estado) -> Accao:
        return self.decidir(estado).accao
