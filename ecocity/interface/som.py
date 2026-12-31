"""Toca os sons do jogo. Sem placa de som, ou sem os ficheiros, o jogo segue em silêncio."""

from pathlib import Path

import pygame

PASTA = Path(__file__).resolve().parent / "sons"
NOMES = (
    *("construir", "demolir", "poupar", "recusa"),
    *("evento", "missao", "vitoria", "derrota"),
)


class Som:
    def __init__(self, ligado: bool = True, pasta: Path = PASTA):
        self.ligado = ligado
        self._sons: dict[str, pygame.mixer.Sound] = {}
        try:
            pygame.mixer.init()
            self._sons = {n: pygame.mixer.Sound(str(pasta / f"{n}.wav")) for n in NOMES}
        except (pygame.error, FileNotFoundError):
            self._sons = {}

    @property
    def quantos(self) -> int:
        return len(self._sons)

    def mudar_volume(self, volume: int) -> None:
        """De 0 a 100."""
        for som in self._sons.values():
            som.set_volume(volume / 100)

    def tocar(self, nomes: list[str]) -> None:
        """Um de cada vez: o último é o mais importante."""
        if self.ligado and nomes and (som := self._sons.get(nomes[-1])):
            som.play()
