"""Cria os sons do jogo com ondas e ruído: não há gravações de ninguém.

Uso: ``python -m scripts.criar_sons``. Os ficheiros saem sempre iguais.
"""

import wave
from array import array
from math import exp, pi, sin, tanh
from pathlib import Path
from random import Random

PASTA = Path(__file__).resolve().parents[1] / "ecocity" / "interface" / "sons"
TAXA = 22_050  # amostras por segundo
VOLUME = 0.32  # baixo: é para acompanhar, e não para assustar

DO, RE, MI, SOL, LA, DO2, MI2 = 523.25, 587.33, 659.25, 783.99, 880.0, 1046.5, 1318.5


class Pista:
    """Uma lista de amostras onde se vão somando notas e pancadas."""

    def __init__(self, segundos: float):
        self.amostras = [0.0] * round(segundos * TAXA)

    def nota(self, tom: float, inicio: float, dura: float, forca: float = 1.0) -> None:
        """Como uma marimba: ataque rápido, e os harmónicos morrem antes do som principal."""
        primeira = round(inicio * TAXA)
        for i in range(round(dura * TAXA)):
            if primeira + i >= len(self.amostras):
                return
            t = i / TAXA
            ataque = min(1.0, t / 0.004)
            som = sin(2 * pi * tom * t) * exp(-5 * t / dura)
            som += 0.35 * sin(2 * pi * 4 * tom * t) * exp(-14 * t / dura)
            self.amostras[primeira + i] += forca * ataque * som

    def descida(self, de: float, ate: float, inicio: float, dura: float, forca: float) -> None:
        """Um tom que escorrega: uma pancada surda, se for grave e curto."""
        primeira, fase, total = round(inicio * TAXA), 0.0, round(dura * TAXA)
        for i in range(total):
            parte = i / total
            fase += 2 * pi * (de + (ate - de) * parte) / TAXA
            ataque = min(1.0, i / TAXA / 0.003)
            self.amostras[primeira + i] += forca * ataque * sin(fase) * exp(-4 * parte)

    def ruido(self, inicio: float, dura: float, forca: float, suave: float, acaso: Random) -> None:
        """Terra ou entulho. ``suave`` perto de 1 tira os agudos."""
        primeira, total, antes = round(inicio * TAXA), round(dura * TAXA), 0.0
        for i in range(total):
            antes = suave * antes + (1 - suave) * acaso.uniform(-1, 1)
            self.amostras[primeira + i] += forca * antes * exp(-5 * i / total)

    def guardar(self, ficheiro: Path) -> None:
        fim = round(0.01 * TAXA)  # apaga-se no fim, para não estalar
        total = len(self.amostras)
        valores = [
            round(32_767 * VOLUME * tanh(a) * min(1.0, (total - i) / fim))
            for i, a in enumerate(self.amostras)
        ]
        with wave.open(str(ficheiro), "wb") as saida:
            saida.setnchannels(1)
            saida.setsampwidth(2)
            saida.setframerate(TAXA)
            saida.writeframes(array("h", valores).tobytes())


def _construir(acaso: Random) -> Pista:
    pista = Pista(0.32)
    pista.descida(190, 80, 0, 0.14, 1.1)
    pista.ruido(0, 0.07, 1.6, 0.6, acaso)
    pista.nota(MI, 0.07, 0.24, 0.45)
    return pista


def _demolir(acaso: Random) -> Pista:
    pista = Pista(0.6)
    for inicio, forca in ((0, 2.6), (0.12, 1.8), (0.22, 1.2)):
        pista.ruido(inicio, 0.3, forca, 0.88, acaso)
        pista.descida(110, 50, inicio, 0.2, 0.7 * forca / 2.6)
    return pista


def _notas(segundos: float, *notas: tuple[float, float, float]) -> Pista:
    pista = Pista(segundos)
    for tom, inicio, dura in notas:
        pista.nota(tom, inicio, dura, 0.8)
    return pista


SONS = {
    "construir": _construir,
    "demolir": _demolir,
    "poupar": lambda _: _notas(0.2, (SOL, 0, 0.18)),
    "recusa": lambda _: _notas(0.3, (DO / 2, 0, 0.14), (DO / 2 * 0.94, 0.11, 0.18)),
    "evento": lambda _: _notas(0.75, (LA, 0, 0.35), (MI, 0.16, 0.35), (LA, 0.32, 0.42)),
    "missao": lambda _: _notas(0.6, (SOL, 0, 0.3), (DO2, 0.09, 0.3), (MI2, 0.18, 0.4)),
    "vitoria": lambda _: _notas(
        1.5, (DO, 0, 0.4), (MI, 0.14, 0.4), (SOL, 0.28, 0.4), (DO2, 0.42, 1.0), (MI2, 0.42, 1.0)
    ),
    "derrota": lambda _: _notas(1.2, (SOL / 2, 0, 0.5), (MI / 2, 0.22, 0.5), (DO / 2, 0.44, 0.75)),
}


def main(pasta: Path = PASTA) -> None:
    pasta.mkdir(exist_ok=True)
    for nome, criar in SONS.items():
        criar(Random(nome)).guardar(pasta / f"{nome}.wav")
    print(f"{len(SONS)} sons em {pasta}")


if __name__ == "__main__":
    main()
