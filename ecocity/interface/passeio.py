"""Onde está cada cidadão a cada instante. Não usa Pygame, por isso testa-se sem janela."""

from dataclasses import dataclass

from ecocity.interface.sessao import Quem, Sessao
from ecocity.nucleo.mapa import Casa

PAUSA_MS = 1800  # tempo dentro de cada edifício
ESPACO_MS = 450  # entre a primeira saída de dois cidadãos seguidos


@dataclass
class _Volta:
    """Uma ida e volta entre a habitação e o destino, sempre pelo mesmo caminho."""

    caminho: tuple[Casa, ...]
    duracao_ida: float
    relogio: float

    @property
    def duracao(self) -> float:
        return 2 * (self.duracao_ida + PAUSA_MS)

    def posicao(self) -> tuple[float, float] | None:
        """Coluna e linha, com casas decimais. ``None`` se estiver dentro de um edifício."""
        t = self.relogio
        if t < 0 or self.duracao_ida == 0:
            return None
        if t <= self.duracao_ida:
            parte = t / self.duracao_ida
        elif self.duracao_ida + PAUSA_MS <= t <= 2 * self.duracao_ida + PAUSA_MS:
            parte = 1 - (t - self.duracao_ida - PAUSA_MS) / self.duracao_ida
        else:
            return None
        ponto = parte * (len(self.caminho) - 1)
        i = min(int(ponto), len(self.caminho) - 2)
        (x0, y0), (x1, y1) = self.caminho[i], self.caminho[i + 1]
        return x0 + (x1 - x0) * (ponto - i), y0 + (y1 - y0) * (ponto - i)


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

    def posicoes(self) -> dict[Quem, tuple[float, float]]:
        """Só quem anda na rua."""
        vivos = self.sessao.escolhas()  # com o jogo em pausa, a cidade pode ter mudado
        todas = {q: volta.posicao() for q, volta in self._voltas.items() if q in vivos}
        return {quem: p for quem, p in todas.items() if p}
