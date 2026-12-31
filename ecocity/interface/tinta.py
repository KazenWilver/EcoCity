"""Desenha os painéis em pontos lógicos e pinta-os em pontos do ecrã.

Os painéis pensam sempre numa janela de cerca de 1280 × 720. Num ecrã maior, cada forma e cada
letra é desenhada já no tamanho final, por isso nada fica desfocado.
"""

from functools import lru_cache

import pygame

_escala = 1.0


def mudar_escala(valor: float) -> None:
    global _escala
    _escala = valor


def escala() -> float:
    return _escala


def px(valor: float) -> int:
    return round(valor * _escala)


def ponto(posicao) -> tuple[int, int]:
    return px(posicao[0]), px(posicao[1])


def logico(posicao) -> tuple[int, int]:
    """De um ponto do ecrã, por exemplo o do rato, a um ponto lógico."""
    return round(posicao[0] / _escala), round(posicao[1] / _escala)


def caixa(rect) -> pygame.Rect:
    x, y, w, h = rect
    # Arredonda-se cada borda, e não a largura: assim as caixas vizinhas continuam a encostar.
    return pygame.Rect(px(x), px(y), px(x + w) - px(x), px(y + h) - px(y))


def _grossura(linha: int) -> int:
    return max(1, px(linha)) if linha else 0


def rect(ecra, cor, medidas, linha: int = 0, border_radius: int = 0) -> None:
    pygame.draw.rect(ecra, cor, caixa(medidas), _grossura(linha), border_radius=px(border_radius))


def circle(ecra, cor, centro, raio: float, linha: int = 0) -> None:
    pygame.draw.circle(ecra, cor, ponto(centro), max(1, px(raio)), _grossura(linha))


def line(ecra, cor, a, b, largura: int = 1) -> None:
    pygame.draw.line(ecra, cor, ponto(a), ponto(b), _grossura(largura))


def lines(ecra, cor, fechada: bool, pontos, largura: int = 1) -> None:
    pygame.draw.lines(ecra, cor, fechada, [ponto(p) for p in pontos], _grossura(largura))


def polygon(ecra, cor, pontos) -> None:
    pygame.draw.polygon(ecra, cor, [ponto(p) for p in pontos])


@lru_cache(maxsize=64)
def _vidro(tamanho: tuple[int, int], cor: tuple, raio: int, borda: tuple | None):
    imagem = pygame.Surface(tamanho, pygame.SRCALPHA)
    pygame.draw.rect(imagem, cor, imagem.get_rect(), border_radius=raio)
    if borda:
        pygame.draw.rect(imagem, borda, imagem.get_rect(), 1, border_radius=raio)
    return imagem


def vidro(ecra, cor: tuple, medidas, raio: int = 0, borda: tuple | None = None) -> None:
    """Uma caixa que deixa ver a cidade por trás. ``cor`` leva a opacidade no fim."""
    real = caixa(medidas)
    ecra.blit(_vidro(real.size, cor, px(raio), borda), real)


def blit(ecra, imagem: pygame.Surface, premultiplicada: bool = False, **ancora) -> pygame.Rect:
    """Cola uma imagem já feita em pontos do ecrã: ``blit(ecra, i, center=(10, 20))``."""
    ((nome, posicao),) = ancora.items()
    lugar = imagem.get_rect(**{nome: ponto(posicao)})
    modo = pygame.BLEND_PREMULTIPLIED if premultiplicada else 0
    ecra.blit(imagem, lugar, special_flags=modo)
    return lugar
