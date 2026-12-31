"""Desenhos dos edifícios, feitos com formas simples numa grelha de 100 × 100."""

from collections.abc import Callable
from functools import cache

import pygame

from ecocity.interface.sessao import DEMOLIR, KIANDA, PLANEAR, POUPAR
from ecocity.interface.tema import JOGADORES

ESCALA = 2  # desenha-se maior e reduz-se, para as linhas ficarem suaves

BRANCO = (250, 250, 246)
ESCURO = (44, 56, 62)
TIJOLO = (196, 92, 66)
VERDE = (72, 148, 86)
CINZA = (134, 142, 150)
AZUL = (48, 128, 186)
AMARELO = (246, 194, 62)
VERMELHO = (212, 66, 62)


class _Tela:
    def __init__(self):
        self.imagem = pygame.Surface((100 * ESCALA, 100 * ESCALA), pygame.SRCALPHA)

    def rect(self, cor, x, y, w, h, raio=0):
        medidas = [v * ESCALA for v in (x, y, w, h)]
        pygame.draw.rect(self.imagem, cor, medidas, border_radius=raio * ESCALA)

    def circulo(self, cor, x, y, r, linha=0):
        pygame.draw.circle(self.imagem, cor, (x * ESCALA, y * ESCALA), r * ESCALA, linha * ESCALA)

    def forma(self, cor, *pontos):
        pygame.draw.polygon(self.imagem, cor, [(x * ESCALA, y * ESCALA) for x, y in pontos])

    def linha(self, cor, a, b, largura):
        pontos = [(x * ESCALA, y * ESCALA) for x, y in (a, b)]
        pygame.draw.line(self.imagem, cor, *pontos, largura * ESCALA)


def _habitacao(t):
    t.rect(BRANCO, 22, 46, 56, 40)
    t.forma(TIJOLO, (12, 50), (50, 16), (88, 50))
    t.rect(ESCURO, 42, 62, 16, 24)


def _comercio(t):
    t.rect(BRANCO, 16, 40, 68, 46)
    for i in range(4):
        t.rect(VERMELHO if i % 2 == 0 else AMARELO, 12 + 19 * i, 20, 19, 26, 4)
    t.rect(AZUL, 24, 56, 28, 20)
    t.rect(ESCURO, 60, 56, 16, 30)


def _industria(t):
    t.rect(CINZA, 66, 14, 14, 50)
    t.forma(TIJOLO, (12, 86), (12, 48), (34, 62), (34, 48), (56, 62), (56, 48), (88, 62), (88, 86))
    for x in (22, 44, 66):
        t.rect(AMARELO, x, 70, 12, 9)


def _central(t):
    t.rect(CINZA, 18, 34, 42, 52, 6)
    t.rect(TIJOLO, 66, 12, 14, 74)
    t.forma(AMARELO, (44, 38), (26, 64), (38, 64), (32, 82), (54, 54), (41, 54))


def _solar(t):
    t.circulo(AMARELO, 74, 26, 13)
    t.forma(AZUL, (24, 42), (84, 42), (74, 76), (10, 76))
    t.linha(BRANCO, (17, 59), (79, 59), 3)
    t.linha(BRANCO, (44, 42), (31, 76), 3)
    t.linha(BRANCO, (64, 42), (53, 76), 3)
    t.linha(ESCURO, (44, 76), (44, 88), 5)


def _eta(t):
    t.forma(AZUL, (50, 10), (74, 50), (26, 50))
    t.circulo(AZUL, 50, 60, 27)
    t.circulo(BRANCO, 41, 64, 7)


def _parque(t):
    t.rect(TIJOLO, 45, 58, 10, 30)
    t.circulo(VERDE, 34, 46, 21)
    t.circulo(VERDE, 66, 46, 21)
    t.circulo(VERDE, 50, 30, 21)


def _escola(t):
    t.rect(AMARELO, 12, 48, 76, 38)
    t.forma(TIJOLO, (30, 48), (50, 28), (70, 48))
    t.linha(ESCURO, (50, 30), (50, 8), 4)
    t.forma(VERMELHO, (52, 8), (72, 15), (52, 22))
    t.rect(ESCURO, 43, 62, 14, 24)
    t.rect(AZUL, 20, 58, 14, 12)
    t.rect(AZUL, 66, 58, 14, 12)


def _clinica(t):
    t.rect(BRANCO, 14, 18, 72, 68, 8)
    t.rect(VERMELHO, 42, 28, 16, 48)
    t.rect(VERMELHO, 26, 44, 48, 16)


def _paragem(t):
    # Candongueiro: metade de cima branca, metade de baixo azul.
    t.rect(AZUL, 10, 28, 80, 46, 10)
    t.rect(BRANCO, 10, 28, 80, 24, 10)
    for x in (18, 40, 62):
        t.rect(ESCURO, x, 34, 17, 13)
    for x in (28, 72):
        t.circulo(ESCURO, x, 75, 10)
        t.circulo(CINZA, x, 75, 4)


def _reciclagem(t):
    t.forma(VERDE, (24, 34), (76, 34), (70, 88), (30, 88))
    t.rect(VERDE, 18, 20, 64, 11, 4)
    t.rect(VERDE, 41, 12, 18, 10, 3)
    for x in (40, 50, 60):
        t.linha(BRANCO, (x, 44), (x, 78), 4)


def _planear(t):
    # Planta da cidade com um marcador.
    t.rect(BRANCO, 12, 30, 76, 58, 6)
    for x in (31, 50, 69):
        t.linha(CINZA, (x, 32), (x, 86), 2)
    for y in (49, 68):
        t.linha(CINZA, (14, y), (86, y), 2)
    t.forma(VERMELHO, (34, 32), (66, 32), (50, 70))
    t.circulo(VERMELHO, 50, 26, 18)
    t.circulo(BRANCO, 50, 26, 7)


def _kianda(t):
    # Espírito das águas: cabelo de ondas, rosto e o rio por baixo.
    for x, y, r in ((30, 34, 17), (70, 34, 17), (50, 22, 18), (24, 56, 13), (76, 56, 13)):
        t.circulo(AZUL, x, y, r)
    t.circulo(PELE, 50, 42, 20)
    t.circulo(ESCURO, 43, 41, 3)
    t.circulo(ESCURO, 57, 41, 3)
    t.rect(ESCURO, 44, 51, 12, 3, 1)
    t.rect(AZUL, 10, 72, 80, 18, 8)
    for x in (22, 42, 62, 82):
        t.circulo(BRANCO, x - 2, 80, 6, 2)


def _demolir(t):
    t.linha(TIJOLO, (24, 84), (60, 40), 9)
    t.forma(CINZA, (40, 26), (56, 12), (86, 44), (70, 58))


def _poupar(t):
    t.circulo(AMARELO, 50, 50, 36)
    t.circulo((206, 150, 36), 50, 50, 28, 5)
    t.rect((206, 150, 36), 46, 34, 8, 32, 2)


def _estudante(t):
    t.rect(ESCURO, 20, 44, 60, 40, 10)  # mochila
    _corpo(t, AMARELO)


def _trabalhador(t):
    _corpo(t, VERMELHO)
    t.forma(AMARELO, (28, 26), (34, 8), (66, 8), (72, 26))  # capacete
    t.rect(ESCURO, 24, 24, 52, 6)


def _idoso(t):
    _corpo(t, (150, 110, 190))
    t.circulo(BRANCO, 50, 18, 13)  # cabelo branco
    t.circulo(PELE, 50, 28, 12)
    t.linha(ESCURO, (86, 48), (86, 98), 7)  # bengala


def _familia(t):
    _corpo(t, VERDE, 34)
    t.circulo(ESCURO, 78, 52, 14)  # criança
    t.rect(ESCURO, 62, 62, 32, 36, 10)
    t.circulo(PELE, 78, 52, 10)
    t.rect(VERDE, 66, 66, 24, 28, 7)


PELE = (138, 90, 60)


def _corpo(t, cor, x=50):
    """Cabeça e tronco, com contorno escuro para se ver em qualquer fundo."""
    t.circulo(ESCURO, x, 26, 20)
    t.rect(ESCURO, x - 24, 42, 48, 56, 14)
    t.circulo(PELE, x, 26, 15)
    t.rect(cor, x - 18, 48, 36, 45, 10)


_DESENHOS: dict[str, Callable[[_Tela], None]] = {
    "habitacao": _habitacao,
    "comercio": _comercio,
    "industria": _industria,
    "central_gasoleo": _central,
    "parque_solar": _solar,
    "eta": _eta,
    "parque": _parque,
    "escola": _escola,
    "clinica": _clinica,
    "paragem": _paragem,
    "reciclagem": _reciclagem,
    "estudante": _estudante,
    "trabalhador": _trabalhador,
    "idoso": _idoso,
    "familia": _familia,
    PLANEAR: _planear,
    KIANDA: _kianda,
    DEMOLIR: _demolir,
    POUPAR: _poupar,
}


@cache
def icone(nome: str, lado: int, alfa: int = 255) -> pygame.Surface:
    tela = _Tela()
    _DESENHOS[nome](tela)
    imagem = pygame.transform.smoothscale(tela.imagem, (lado, lado))
    imagem.set_alpha(alfa)
    return imagem


@cache
def edificio(nome: str, dono: int, lado: int, alfa: int = 255) -> pygame.Surface:
    """Desenho do edifício com a moldura na cor do dono."""
    imagem = pygame.Surface((lado, lado), pygame.SRCALPHA)
    fora = imagem.get_rect().inflate(-4, -4)
    pygame.draw.rect(imagem, JOGADORES[dono], fora, border_radius=7)
    pygame.draw.rect(imagem, (226, 234, 226), fora.inflate(-6, -6), border_radius=4)
    dentro = icone(nome, lado - 10)
    imagem.blit(dentro, dentro.get_rect(center=fora.center))
    if dono:
        # O canto cheio diz de quem é, mesmo sem distinguir as cores.
        canto = [fora.topright, (fora.right - lado // 3, fora.y), (fora.right, fora.y + lado // 3)]
        pygame.draw.polygon(imagem, JOGADORES[dono], canto)
        pygame.draw.line(imagem, ESCURO, canto[1], canto[2], 2)
    imagem.set_alpha(alfa)
    return imagem
