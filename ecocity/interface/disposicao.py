"""Onde fica cada zona da janela, sempre em 1280 × 720."""

from pygame import Rect

from ecocity.interface.sessao import DEMOLIR, KIANDA, PLANEAR, POUPAR
from ecocity.nucleo.mapa import Casa
from ecocity.nucleo.regras import Regras

LARGURA, ALTURA = 1280, 720

TOPO = Rect(0, 0, LARGURA, 52)
AJUDA = Rect(LARGURA - 104, 11, 88, 30)
INICIO = Rect(AJUDA.x - 84, 11, 76, 30)
MAPA = Rect(16, 78, 800, 480)
EVENTO = Rect(16, 55, 800, 21)
MENSAGEM = Rect(16, 562, 800, 28)
INDICADORES = Rect(832, 60, 432, 256)
ESTILO = Rect(INDICADORES.x + 12, INDICADORES.y + 30, 214, 20)
RAIO_X = Rect(832, 324, 432, 266)
FECHAR_GUIA = Rect(RAIO_X.right - 124, RAIO_X.bottom - 38, 110, 26)
PESQUISA = Rect(RAIO_X.right - 148, RAIO_X.y + 6, 138, 24)
ANTERIOR = Rect(RAIO_X.x + 14, RAIO_X.y + 34, 26, 20)
PROXIMA = ANTERIOR.move(30, 0)
PORQUE = Rect(RAIO_X.right - 78, RAIO_X.y + 77, 68, 19)
MENU = Rect(16, 596, 1248, 112)
SEGUINTE = Rect(RAIO_X.x + 8, RAIO_X.bottom - 24, RAIO_X.w - 16, 20)


def linha_do_plano(i: int) -> Rect:
    """Linha do edifício ``i`` no painel "Onde construir?"."""
    return Rect(RAIO_X.x + 8, RAIO_X.y + 56 + 22 * i, RAIO_X.w - 16, 21)


def linha_do_conselho(i: int) -> Rect:
    """Linha do conselho ``i`` no painel da Kianda."""
    return Rect(RAIO_X.x + 8, RAIO_X.y + 38 + 22 * i, RAIO_X.w - 16, 21)


def linha_da_candidata(i: int) -> Rect:
    """Linha da jogada ``i`` na comparação do Raio-X."""
    return Rect(RAIO_X.x + 8, RAIO_X.y + 152 + 17 * i, RAIO_X.w - 16, 17)


class Disposicao:
    """Posições que dependem do mapa e do catálogo de edifícios."""

    def __init__(self, regras: Regras):
        self.mapa = regras.mapa
        self.lado = min(MAPA.w // self.mapa.colunas, MAPA.h // self.mapa.linhas)
        escolhas = [*regras.edificios, PLANEAR, KIANDA, DEMOLIR, POUPAR]
        passo = MENU.w / len(escolhas)
        self.botoes = {
            escolha: Rect(round(MENU.x + i * passo), MENU.y, round(passo) - 6, MENU.h)
            for i, escolha in enumerate(escolhas)
        }

    def rect_casa(self, casa: Casa) -> Rect:
        x, y = casa
        return Rect(MAPA.x + x * self.lado, MAPA.y + y * self.lado, self.lado, self.lado)

    def ponto(self, posicao: tuple[float, float]) -> tuple[int, int]:
        """Centro de uma posição do mapa, que pode ficar entre duas casas."""
        x, y = posicao
        return round(MAPA.x + (x + 0.5) * self.lado), round(MAPA.y + (y + 0.5) * self.lado)

    def casa_em(self, posicao: tuple[int, int]) -> Casa | None:
        casa = (
            (posicao[0] - MAPA.x) // self.lado,
            (posicao[1] - MAPA.y) // self.lado,
        )
        return casa if self.mapa.contem(casa) else None

    def botao_em(self, posicao: tuple[int, int]) -> str | None:
        return next((e for e, r in self.botoes.items() if r.collidepoint(posicao)), None)
