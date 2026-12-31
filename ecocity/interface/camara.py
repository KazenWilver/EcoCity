"""De casas do mapa a pontos do ecrã, e de volta. Não usa Pygame, por isso testa-se sem janela.

Cada casa é um losango com ``lado`` pontos de largura e metade de altura. A coluna cresce para
baixo e para a direita; a linha, para baixo e para a esquerda.
"""

LADOS = (32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192)  # múltiplos de 4: as contas dão certas
FOLGA = 3  # casas que se podem ver para lá da borda do mapa
SUAVIDADE_MS = 90  # quanto demora a câmara a apanhar o sítio para onde vai


class Camara:
    def __init__(self, colunas: int, linhas: int):
        self.colunas, self.linhas = colunas, linhas
        self.lado = 64
        self.centro = (408, 310)  # ponto do ecrã onde se vê o foco
        self.foco = (colunas / 2, linhas / 2)
        self._alvo = self.foco

    @property
    def origem(self) -> tuple[int, int]:
        """Ponto do ecrã onde fica o canto de cima da casa ``(0, 0)``."""
        x, y = self.foco
        return (
            round(self.centro[0] - (x - y) * self.lado / 2),
            round(self.centro[1] - (x + y) * self.lado / 4),
        )

    def ponto(self, x: float, y: float) -> tuple[int, int]:
        """Onde se vê o canto ``(x, y)``. O meio da casa ``(3, 2)`` é ``(3.5, 2.5)``."""
        x0, y0 = self.origem
        return round(x0 + (x - y) * self.lado / 2), round(y0 + (x + y) * self.lado / 4)

    def mundo(self, ponto: tuple[float, float]) -> tuple[float, float]:
        """O contrário de ``ponto``."""
        x0, y0 = self.origem
        diferenca = (ponto[0] - x0) / (self.lado / 2)
        soma = (ponto[1] - y0) / (self.lado / 4)
        return (soma + diferenca) / 2, (soma - diferenca) / 2

    def casa(self, ponto: tuple[float, float]) -> tuple[int, int]:
        """A casa por baixo do ponto. Pode ficar fora do mapa."""
        x, y = self.mundo(ponto)
        return int(x // 1), int(y // 1)

    def _dentro(self, x: float, y: float) -> tuple[float, float]:
        return (
            min(max(x, -FOLGA), self.colunas + FOLGA),
            min(max(y, -FOLGA), self.linhas + FOLGA),
        )

    def olhar(self, x: float, y: float, ja: bool = False) -> None:
        """Leva o foco a um sítio, com suavidade ou ``ja``."""
        self._alvo = self._dentro(x, y)
        if ja:
            self.foco = self._alvo

    def deslizar(self, dx: float, dy: float) -> None:
        """Move a vista em pontos do ecrã, como quem arrasta um papel."""
        diferenca, soma = -dx / (self.lado / 2), -dy / (self.lado / 4)
        x, y = self.foco
        self.olhar(x + (soma + diferenca) / 2, y + (soma - diferenca) / 2, ja=True)

    def aproximar(self, passos: int, ponto: tuple[float, float] | None = None) -> bool:
        """Muda o tamanho das casas. O que está por baixo do ``ponto`` fica no sítio."""
        i = min(max(LADOS.index(self.lado) + passos, 0), len(LADOS) - 1)
        if LADOS[i] == self.lado:
            return False
        ponto = ponto or self.centro
        x, y = self.mundo(ponto)
        self.lado = LADOS[i]
        novo_x, novo_y = self.mundo(ponto)
        self.olhar(self.foco[0] + x - novo_x, self.foco[1] + y - novo_y, ja=True)
        return True

    def enquadrar(self, cantos: tuple[int, int, int, int], area: tuple[int, int]) -> None:
        """O maior tamanho em que as colunas e linhas de ``cantos`` cabem na ``area``."""
        x0, y0, x1, y1 = cantos
        passos = (x1 - x0) + (y1 - y0)
        cabem = [n for n in LADOS if passos * n / 2 <= area[0] and passos * n / 4 <= area[1]]
        self.lado = cabem[-1] if cabem else LADOS[0]
        self.olhar((x0 + x1) / 2, (y0 + y1) / 2, ja=True)

    def passar_tempo(self, ms: float) -> None:
        parte = min(1.0, ms / SUAVIDADE_MS)
        (x, y), (ax, ay) = self.foco, self._alvo
        if abs(ax - x) + abs(ay - y) < 0.01:
            self.foco = self._alvo
        else:
            self.foco = (x + (ax - x) * parte, y + (ay - y) * parte)
