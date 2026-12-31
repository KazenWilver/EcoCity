"""A conversa com o Willfredy: a lista de conselhos e o "Porquê?" de cada um. Não usa Pygame."""

from itertools import takewhile
from math import ceil

from ecocity.logica.conselheiro import Conselho, Parecer, Porque
from ecocity.logica.termos import Atomo
from ecocity.nucleo.mapa import Casa

POR_PAGINA = 9  # conselhos que cabem na lista


class Conversa:
    """Sem nada aberto, mostra a lista. Cada "Porquê?" aberto fica por cima do anterior."""

    def __init__(self, parecer: Parecer, do_rival: bool = False):
        self.parecer = parecer
        self.do_rival = do_rival  # a lógica de uma jogada já feita, e não a da tua cidade
        self.abertos: list[tuple[Atomo, int]] = []  # facto e qual das suas razões se vê
        self.pagina = 0

    @property
    def paginas(self) -> int:
        return max(1, ceil(len(self.parecer.conselhos) / POR_PAGINA))

    @property
    def visiveis(self) -> tuple[Conselho, ...]:
        """Os conselhos da página à vista."""
        comeco = self.pagina * POR_PAGINA
        return self.parecer.conselhos[comeco : comeco + POR_PAGINA]

    @property
    def porque(self) -> Porque | None:
        """A explicação à vista, ou ``None`` se é a lista que se vê."""
        return self.parecer.porque(*self.abertos[-1]) if self.abertos else None

    @property
    def casas(self) -> set[Casa]:
        """As casas do mapa de que a explicação à vista fala."""
        return self.parecer.casas(*self.abertos[-1]) if self.abertos else set()

    @property
    def conselho(self) -> Conselho | None:
        """O conselho de onde partiu a explicação."""
        if not self.abertos:
            return None
        return next(c for c in self.parecer.conselhos if self.abertos[0][0] in c.factos)

    @property
    def _alternativas(self) -> list[tuple[Atomo, int]]:
        """Todas as explicações do que está aberto: cada habitação e cada razão."""
        factos = self.conselho.factos if len(self.abertos) == 1 else (self.abertos[-1][0],)
        return [(f, razao) for f in factos for razao in range(self.parecer.razoes(f))]

    @property
    def lugar(self) -> tuple[int, int]:
        """Que explicação se está a ver, e quantas há: ``(1, 3)``."""
        return self._alternativas.index(self.abertos[-1]) + 1, len(self._alternativas)

    # Pedidos

    def mudar_parecer(self, parecer: Parecer) -> None:
        """A cidade mudou. O que já não é verdade fecha-se."""
        self.parecer = parecer
        self.pagina = min(self.pagina, self.paginas - 1)
        # As razões podem ter mudado de ordem: volta-se à primeira.
        abertos, self.abertos = [facto for facto, _ in self.abertos], []
        if abertos and any(abertos[0] in c.factos for c in parecer.conselhos):
            continuam = takewhile(parecer.razoes, abertos)
            self.abertos = [(facto, 0) for facto in continuam]

    def abrir_conselho(self, i: int) -> None:
        """Abre o "Porquê?" do conselho ``i`` da página."""
        if i < len(self.visiveis):
            self.abertos = [(self.visiveis[i].factos[0], 0)]

    def abrir_facto(self, facto: Atomo) -> None:
        """Abre logo o "Porquê?" de um conselho, sem passar pela lista."""
        self.abertos = [(facto, 0)]

    def aprofundar(self, facto: Atomo) -> None:
        """Abre o "Porquê?" de uma linha da explicação. O que foi percebido não tem mais nada."""
        if facto != self.abertos[-1][0] and self.parecer.razoes(facto):
            self.abertos.append((facto, 0))

    def seguinte(self) -> None:
        """A explicação seguinte do mesmo conselho ou, na lista, a página seguinte."""
        if not self.abertos:
            self.pagina = (self.pagina + 1) % self.paginas
            return
        i, total = self.lugar
        self.abertos[-1] = self._alternativas[i % total]

    def recuar(self) -> bool:
        """Volta um passo atrás. ``False`` se já estava na lista."""
        if not self.abertos:
            return False
        self.abertos.pop()
        return True
