"""A hora do dia e o tempo que faz. Não usa Pygame.

A hora só depende do turno: dez turnos são um dia. É só para ver, não muda nenhuma conta do jogo.
O tempo é o evento que está a acontecer, e esse sim muda a água, a energia e o rio.
"""

from dataclasses import dataclass, field
from math import cos, exp, pi

from ecocity.nucleo.estado import Estado

TURNOS_POR_DIA = 10
COMECO = 0.33  # oito da manhã; 0 é a meia-noite
DEMORA_MS = 1100  # quanto demora a mudar a luz e o tempo
NOITE = (132, 146, 206)
POR_DO_SOL = (255, 208, 164)
# A cor que cada evento dá à cidade.
CORES = {
    "chuva": (190, 202, 220),
    "neve": (240, 244, 252),
    "seca": (255, 234, 192),
}

Cor = tuple[int, int, int]


def _suave(valor: float) -> float:
    t = min(1.0, max(0.0, valor))
    return t * t * (3 - 2 * t)


def _misturar(a: Cor, b: Cor, parte: float) -> tuple[float, ...]:
    return tuple(x + (y - x) * parte for x, y in zip(a, b, strict=True))


def hora_do(estado: Estado) -> float:
    """Dias desde o começo. A parte decimal é a hora: 0,5 é o meio-dia."""
    return COMECO + (estado.turno - 1 + estado.jogador / 2) / TURNOS_POR_DIA


def escuridao(hora: float) -> float:
    """0 de dia e 1 à noite, com a passagem ao fim da tarde e ao nascer do Sol."""
    altura = -cos(2 * pi * hora)
    return _suave((0.25 - altura) / 0.6)


def _perto_do_horizonte(hora: float) -> float:
    return max(0.0, 1 - abs(-cos(2 * pi * hora) - 0.1) / 0.4)


@dataclass
class Ambiente:
    hora: float | None = None  # ``None`` antes da primeira imagem
    tempo: dict[str, float] = field(default_factory=dict)  # quanto se vê de cada evento, até 1
    _alvo: float = COMECO
    _agora: frozenset[str] = frozenset()

    def mudar(self, estado: Estado) -> None:
        self._alvo = hora_do(estado)
        self._agora = frozenset(e.tipo for e in estado.eventos if e.activo(estado.turno))
        if self.hora is None or self.hora > self._alvo:  # partida nova
            self.hora = self._alvo
            self.tempo = dict.fromkeys(self._agora, 1.0)

    def passar_tempo(self, ms: float) -> None:
        if self.hora is None:
            return
        parte = 1 - exp(-ms / DEMORA_MS)
        self.hora += (self._alvo - self.hora) * parte
        for tipo in self._agora | self.tempo.keys():
            quanto = self.tempo.get(tipo, 0.0)
            self.tempo[tipo] = quanto + ((tipo in self._agora) - quanto) * parte
        self.tempo = {t: q for t, q in self.tempo.items() if q > 0.02}

    @property
    def noite(self) -> float:
        return 0.0 if self.hora is None else escuridao(self.hora)

    @property
    def apagao(self) -> bool:
        return self.tempo.get("avaria", 0) > 0.5

    @property
    def cor(self) -> Cor:
        """Por que cor se multiplica a cidade. Vai aos saltos, para guardar as imagens feitas."""
        if self.hora is None:
            return (255, 255, 255)
        cor = _misturar((255, 255, 255), NOITE, self.noite)
        sol = _misturar((255, 255, 255), POR_DO_SOL, _perto_do_horizonte(self.hora))
        cor = [a * b / 255 for a, b in zip(cor, sol, strict=True)]
        for tipo, quanto in self.tempo.items():
            if tipo in CORES:
                tom = _misturar((255, 255, 255), CORES[tipo], quanto)
                cor = [a * b / 255 for a, b in zip(cor, tom, strict=True)]
        return tuple(min(255, round(v / 8) * 8) if v < 250 else 255 for v in cor)
