"""Onde fica cada zona da janela, em pontos lógicos.

As medidas são para 1280 × 720. Num ecrã com outra forma, cada caixa fica presa ao seu lado:
``ajustar`` muda-as no sítio, por isso quem as importou vê logo a posição nova.
"""

from pygame import Rect

from ecocity.interface import tinta
from ecocity.interface.camara import Camara
from ecocity.interface.sessao import CONSELHEIRO, DEMOLIR, MELHORAR, PLANEAR, POUPAR
from ecocity.nucleo.mapa import Casa, Mapa
from ecocity.nucleo.regras import Regras

LARGURA, ALTURA = 1280, 720

# A que se prende cada caixa: "direita", "baixo", "meio" ou os dois primeiros juntos.
_presas: list[tuple[Rect, tuple[int, int], str]] = []


def prender(rect: Rect, *lados: str) -> Rect:
    _presas.append((rect, rect.topleft, " ".join(lados)))
    return rect


def prender_todas(botoes: dict, *lados: str) -> dict:
    for rect in botoes.values():
        prender(rect, *lados)
    return botoes


def ajustar(largura: int, altura: int) -> None:
    """Põe cada caixa no sítio certo para uma janela com estas medidas lógicas."""
    dx, dy = largura - LARGURA, altura - ALTURA
    for rect, (x, y), lados in _presas:
        if "meio" in lados:
            rect.topleft = x + dx // 2, y + dy // 2
        else:
            rect.topleft = x + dx * ("direita" in lados), y + dy * ("baixo" in lados)
    TOPO.w = largura


def medidas(largura: int, altura: int) -> tuple[float, tuple[int, int]]:
    """A escala dos painéis e o tamanho lógico de uma janela com estes pontos."""
    escala = max(0.5, min(largura / LARGURA, altura / ALTURA))
    return escala, (round(largura / escala), round(altura / escala))


TOPO = Rect(0, 0, LARGURA, 52)
AJUDA = prender(Rect(LARGURA - 104, 11, 88, 30), "direita")
INICIO = prender(Rect(AJUDA.x - 84, 11, 76, 30), "direita")
EVENTO = Rect(16, 60, 800, 24)
MENSAGEM = prender(Rect(16, 560, 800, 30), "baixo")
MINIMAPA = prender(Rect(16, 458, 176, 96), "baixo")
MAIS, MENOS, CENTRAR, PAINEIS = (
    prender(Rect(198, 458 + 25 * i, 30, 21), "baixo") for i in range(4)
)
INDICADORES = prender(Rect(832, 60, 432, 256), "direita")
ESTILO = prender(Rect(INDICADORES.x + 12, INDICADORES.y + 30, 214, 20), "direita")
RAIO_X = prender(Rect(832, 324, 432, 266), "direita")
FECHAR_GUIA = prender(Rect(RAIO_X.right - 124, RAIO_X.bottom - 38, 110, 26), "direita")
PESQUISA = prender(Rect(RAIO_X.right - 148, RAIO_X.y + 6, 138, 24), "direita")
ANTERIOR = prender(Rect(RAIO_X.x + 14, RAIO_X.y + 34, 26, 20), "direita")
PROXIMA = prender(ANTERIOR.move(30, 0), "direita")
PORQUE = prender(Rect(RAIO_X.right - 78, RAIO_X.y + 77, 68, 19), "direita")
MENU = prender(Rect(16, 596, 1248, 112), "baixo")
SEGUINTE = prender(Rect(RAIO_X.x + 8, RAIO_X.bottom - 24, RAIO_X.w - 16, 20), "direita")


def linha_do_indicador(i: int) -> Rect:
    """Linha do indicador ``i``: três deles abrem um mapa de calor."""
    return Rect(INDICADORES.x + 6, INDICADORES.y + 50 + 33 * i, INDICADORES.w - 12, 32)


def linha_do_plano(i: int) -> Rect:
    """Linha do edifício ``i`` no painel "Onde construir?"."""
    return Rect(RAIO_X.x + 8, RAIO_X.y + 56 + 22 * i, RAIO_X.w - 16, 21)


def linha_do_conselho(i: int) -> Rect:
    """Linha do conselho ``i`` no painel do Willfredy."""
    return Rect(RAIO_X.x + 8, RAIO_X.y + 38 + 22 * i, RAIO_X.w - 16, 21)


def linha_da_candidata(i: int) -> Rect:
    """Linha da jogada ``i`` na comparação do Raio-X."""
    return Rect(RAIO_X.x + 8, RAIO_X.y + 152 + 17 * i, RAIO_X.w - 16, 17)


class Disposicao:
    """O menu, que depende do catálogo de edifícios, e o mapa, visto pela câmara."""

    def __init__(self, regras: Regras):
        escolhas = [*regras.edificios, PLANEAR, CONSELHEIRO, MELHORAR, DEMOLIR, POUPAR]
        passo = 1248 / len(escolhas)
        base = MENU.y  # a janela pode já não ter 720 de altura
        MENU.y = next(y for rect, (_, y), _ in _presas if rect is MENU)
        self.botoes = {
            escolha: prender(Rect(round(16 + i * passo), MENU.y, round(passo) - 6, MENU.h), "baixo")
            for i, escolha in enumerate(escolhas)
        }
        for rect in (MENU, *self.botoes.values()):
            rect.y = base
        self.tapa: tuple[Rect, ...] = ()  # os painéis que estão por cima do mapa
        self.mudar_mapa(regras.mapa)

    def mudar_mapa(self, mapa: Mapa) -> None:
        self.mapa = mapa
        self.camara = Camara(mapa.colunas, mapa.linhas)

    @property
    def lado(self) -> int:
        return self.camara.lado

    def centrar_em(self, livre: Rect) -> None:
        """O foco da câmara fica a meio da parte do ecrã que os painéis não tapam."""
        self.camara.centro = tinta.caixa(livre).center

    def ver_distrito(self, jogador: int, livre: Rect) -> None:
        """O distrito de um jogador, com a margem e o rio."""
        fim = self.mapa.colunas // 2 + 1
        colunas = (0, fim) if jogador == 0 else (self.mapa.colunas - fim, self.mapa.colunas)
        cantos = (colunas[0], 0, colunas[1], self.mapa.linhas)
        self.centrar_em(livre)
        self.camara.enquadrar(cantos, tinta.caixa(livre).size)

    def ver_tudo(self, livre: Rect) -> None:
        self.centrar_em(livre)
        cantos = (0, 0, self.mapa.colunas, self.mapa.linhas)
        self.camara.enquadrar(cantos, tinta.caixa(livre).size)

    def meio(self, casa: Casa) -> tuple[int, int]:
        """O meio da casa, em pontos do ecrã."""
        return self.camara.ponto(casa[0] + 0.5, casa[1] + 0.5)

    def rect_casa(self, casa: Casa) -> Rect:
        """Um rectângulo lógico dentro do losango da casa."""
        x, y = tinta.logico(self.meio(casa))
        largura = max(4, round(self.lado / 2 / tinta.escala()))
        rect = Rect(0, 0, largura, largura // 2)
        rect.center = (x, y)
        return rect

    def tapado(self, posicao: tuple[int, int]) -> bool:
        return any(rect.collidepoint(posicao) for rect in self.tapa)

    def casa_em(self, posicao: tuple[int, int]) -> Casa | None:
        """A casa do mapa por baixo de um ponto lógico, se nenhum painel a tapar."""
        if posicao[0] < 0 or self.tapado(posicao):
            return None
        casa = self.camara.casa(tinta.ponto(posicao))
        return casa if self.mapa.contem(casa) else None

    def botao_em(self, posicao: tuple[int, int]) -> str | None:
        return next((e for e, r in self.botoes.items() if r.collidepoint(posicao)), None)
