"""A conversa com a Kianda: a lista de conselhos e o "Porquê?" de cada um. Não usa Pygame."""

from math import ceil

from ecocity.logica.conselheira import Conselho, Parecer, Porque
from ecocity.logica.termos import Atomo
from ecocity.nucleo.mapa import Casa

POR_PAGINA = 9  # conselhos que cabem na lista


class Conversa:
    """Sem nada aberto, mostra a lista. Cada "Porquê?" aberto fica por cima do anterior."""

    def __init__(self, parecer: Parecer):
        self.parecer = parecer
        self.abertos: list[Atomo] = []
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
        return self.parecer.porque(self.abertos[-1]) if self.abertos else None

    @property
    def casas(self) -> set[Casa]:
        """As casas do mapa de que a explicação à vista fala."""
        return self.parecer.casas(self.abertos[-1]) if self.abertos else set()

    @property
    def conselho(self) -> Conselho | None:
        """O conselho de onde partiu a explicação."""
        if not self.abertos:
            return None
        return next(c for c in self.parecer.conselhos if self.abertos[0] in c.factos)

    @property
    def lugar(self) -> tuple[int, int]:
        """Que sítio do conselho se está a ver, e quantos são: ``(1, 3)``."""
        factos = self.conselho.factos
        return factos.index(self.abertos[0]) + 1, len(factos)

    # Pedidos

    def mudar_parecer(self, parecer: Parecer) -> None:
        """A cidade mudou. O que já não é verdade fecha-se."""
        self.parecer = parecer
        self.pagina = min(self.pagina, self.paginas - 1)
        if self.abertos and not any(self.abertos[0] in c.factos for c in parecer.conselhos):
            self.abertos = []
        while self.abertos and self.abertos[-1] not in parecer.saber:
            self.abertos.pop()

    def abrir_conselho(self, i: int) -> None:
        """Abre o "Porquê?" do conselho ``i`` da página."""
        if i < len(self.visiveis):
            self.abertos = [self.visiveis[i].factos[0]]

    def aprofundar(self, facto: Atomo) -> None:
        """Abre o "Porquê?" de uma linha da explicação. O que foi percebido não tem mais nada."""
        if facto != self.abertos[-1] and self.parecer.saber.prova(facto):
            self.abertos.append(facto)

    def seguinte(self) -> None:
        """O mesmo conselho noutra habitação ou, na lista, a página seguinte."""
        if not self.abertos:
            self.pagina = (self.pagina + 1) % self.paginas
            return
        i, total = self.lugar
        self.abertos = [self.conselho.factos[i % total]]

    def recuar(self) -> bool:
        """Volta um passo atrás. ``False`` se já estava na lista."""
        if not self.abertos:
            return False
        self.abertos.pop()
        return True
