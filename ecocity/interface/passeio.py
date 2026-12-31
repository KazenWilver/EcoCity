"""Onde está cada cidadão a cada instante. Não usa Pygame, por isso testa-se sem janela.

Anda-se sempre pelo passeio do lado direito. Uma casa inteira mede 1.
"""

from dataclasses import dataclass
from functools import lru_cache

from ecocity.interface.sessao import Quem, Sessao
from ecocity.nucleo.mapa import Casa

PAUSA_MS = 1800  # tempo dentro de cada edifício
ESPACO_MS = 450  # entre a primeira saída de dois cidadãos seguidos
BERMA = 0.42  # do meio da rua ao passeio
PORTA = 0.30  # a esta distância do meio do edifício já entrou

SENTIDOS = {(1, 0): 0, (-1, 0): 1, (0, 1): 2, (0, -1): 3}  # a fila da folha de imagens


@dataclass(frozen=True)
class Andar:
    """Onde está quem anda, em casas do mapa, para onde vai e quanto já andou."""

    x: float
    y: float
    sentido: int
    andado: float


@lru_cache(maxsize=1024)
def pela_direita(caminho: tuple[Casa, ...], desvio: float) -> tuple[tuple[float, float], ...]:
    """O mesmo caminho, chegado à direita. Numa esquina corta pelo canto do passeio."""
    passos = [(b[0] - a[0], b[1] - a[1]) for a, b in zip(caminho, caminho[1:], strict=False)]
    pontos = []
    for i, (x, y) in enumerate(caminho):
        antes = passos[i - 1] if i else passos[0]
        depois = passos[i] if i < len(passos) else passos[-1]
        lados = {(-dy, dx) for dx, dy in (antes, depois)}
        dx, dy = (sum(valores) for valores in zip(*lados, strict=True))
        pontos.append((x + desvio * dx, y + desvio * dy))
    return tuple(pontos)


def ao_longo(caminho: tuple[Casa, ...], ponto: float, desvio: float) -> Andar:
    """``ponto`` conta casas desde o começo: 2,5 é a meio da terceira para a quarta."""
    i = min(int(ponto), len(caminho) - 2)
    (x0, y0), (x1, y1) = pela_direita(caminho, desvio)[i : i + 2]
    (a, b), (c, d) = caminho[i], caminho[i + 1]
    parte = ponto - i
    sentido = SENTIDOS[c - a, d - b]
    return Andar(x0 + (x1 - x0) * parte, y0 + (y1 - y0) * parte, sentido, ponto)


@dataclass
class _Volta:
    """Uma ida e volta entre a habitação e o destino, sempre pelo mesmo caminho."""

    caminho: tuple[Casa, ...]
    duracao_ida: float
    relogio: float

    @property
    def duracao(self) -> float:
        return 2 * (self.duracao_ida + PAUSA_MS)

    def andar(self) -> Andar | None:
        """``None`` se estiver dentro de um edifício."""
        t = self.relogio
        if t < 0 or self.duracao_ida == 0:
            return None
        if t <= self.duracao_ida:
            parte, caminho = t / self.duracao_ida, self.caminho
        elif self.duracao_ida + PAUSA_MS <= t <= 2 * self.duracao_ida + PAUSA_MS:
            parte = (t - self.duracao_ida - PAUSA_MS) / self.duracao_ida
            caminho = self.caminho[::-1]
        else:
            return None
        fim = len(caminho) - 1
        ponto = parte * fim
        if ponto < PORTA or ponto > fim - PORTA:
            return None
        return ao_longo(caminho, ponto, BERMA)


class Passeio:
    """Põe cada cidadão a andar pelo caminho que ele próprio escolheu.

    Uma escolha nova só começa quando a volta anterior acaba. Assim ninguém salta
    de um sítio para outro quando o turno muda.
    """

    def __init__(self, sessao: Sessao, ms_por_custo: float):
        self.sessao = sessao
        self.ms_por_custo = ms_por_custo
        self._voltas: dict[Quem, _Volta] = {}

    def limpar(self) -> None:
        """Numa partida nova ninguém vem da cidade antiga."""
        self._voltas = {}

    def passar_tempo(self, ms: int) -> None:
        escolhas = self.sessao.escolhas()
        voltas = {}
        for quem, opcao in escolhas.items():
            volta = self._voltas.get(quem)
            if volta and self._ainda_serve(volta, quem):
                volta.relogio += ms
                if volta.relogio < volta.duracao:
                    voltas[quem] = volta
                    continue
            destino = opcao.destino
            caminho = destino.caminho if destino else ()
            duracao = destino.custo * self.ms_por_custo if destino else 0
            atraso = 0 if volta else -ESPACO_MS * (quem.numero % 12)
            voltas[quem] = _Volta(caminho, duracao, atraso)
        self._voltas = voltas

    def _ainda_serve(self, volta: _Volta, quem: Quem) -> bool:
        """Deixa de servir se demolirem o destino ou se o cidadão mudar de habitação."""
        if not volta.caminho:
            return False
        edificios = self.sessao.estado.edificios
        habitacao = self.sessao.cidadao(quem).habitacao
        return volta.caminho[0] == habitacao and volta.caminho[-1] in edificios

    def posicoes(self) -> dict[Quem, Andar]:
        """Só quem anda na rua."""
        vivos = self.sessao.escolhas()  # com o jogo em pausa, a cidade pode ter mudado
        todas = {q: volta.andar() for q, volta in self._voltas.items() if q in vivos}
        return {quem: p for quem, p in todas.items() if p}
