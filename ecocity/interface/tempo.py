"""O tempo e a noite no ecrã: chuva, neve, pó, candeeiros e bandeirinhas.

O sítio de cada gota sai do número dela e do relógio: não há nada a guardar.
"""

from functools import lru_cache
from math import sin

import pygame

from ecocity.interface import movimento, tinta
from ecocity.interface.disposicao import Disposicao
from ecocity.interface.vida import Vida
from ecocity.nucleo.estado import Estado
from ecocity.nucleo.mapa import Zona

GOTA, FLOCO, PO = (198, 218, 240), (250, 252, 255), (222, 190, 132)
LUZ_DA_RUA = (120, 92, 44)
POSTE = (62, 66, 76)
CORES_DA_FESTA = ((244, 92, 82), (255, 208, 80), (92, 190, 236), (120, 200, 120))


# Candeeiros


def tem_candeeiro(estado: Estado, casa) -> bool:
    x, y = casa
    return (x + 2 * y) % 4 == 0 and estado.regras.mapa.zona(casa) is not Zona.RIO


@lru_cache(maxsize=64)
def poste(lado: int, cor: tuple, aceso: bool):
    """Um candeeiro, com o ponto que assenta no chão."""
    alto, largo = max(6, round(lado * 0.40)), max(4, round(lado * 0.14))
    imagem = pygame.Surface((largo + 4, alto + 4), pygame.SRCALPHA)
    metal = tuple(round(a * b / 255) for a, b in zip(POSTE, cor, strict=True))
    grosso = max(1, lado // 48)
    pygame.draw.line(imagem, metal, (2, alto + 2), (2, 3), grosso)
    pygame.draw.line(imagem, metal, (2, 3), (largo, 3), grosso)
    lampada = (255, 232, 160) if aceso else tuple(min(255, v + 60) for v in metal)
    pygame.draw.circle(imagem, lampada, (largo, 4), max(1, lado // 36))
    return imagem, (2, alto + 2)


@lru_cache(maxsize=48)
def _clarao(lado: int, nivel: int) -> pygame.Surface:
    """Uma mancha de luz no chão, mais forte no meio. Soma-se ao que já lá está."""
    largura, altura = max(8, round(lado * 1.3)), max(4, round(lado * 0.65))
    imagem = pygame.Surface((largura, altura))
    for i in range(12):
        parte = 1 - i / 12
        cor = tuple(round(v * nivel / 6 * ((i + 1) / 12) ** 2) for v in LUZ_DA_RUA)
        caixa = pygame.Rect(0, 0, round(largura * parte), round(altura * parte))
        caixa.center = (largura // 2, altura // 2)
        pygame.draw.ellipse(imagem, cor, caixa)
    return imagem


def claroes(ecra: pygame.Surface, disposicao: Disposicao, estado: Estado, nivel: int) -> None:
    if nivel < 1:
        return
    mancha = _clarao(disposicao.lado, nivel)
    for casa in estado.estradas:
        if tem_candeeiro(estado, casa):
            sitio = mancha.get_rect(center=disposicao.meio(casa))
            ecra.blit(mancha, sitio, special_flags=pygame.BLEND_RGB_ADD)


# O que cai do céu


def _chuva(ecra: pygame.Surface, relogio: float, quanto: float) -> None:
    largura, altura = ecra.get_size()
    comprido = tinta.px(15)
    for i in range(round(260 * quanto)):
        pressa = 1.0 + (i * 37 % 100) / 160
        queda = (relogio * pressa / 620 + i * 0.618) % 1
        y = queda * (altura + 60) - 30
        x = (i * 0.7548 % 1) * (largura + 200) - y * 0.18
        fim = (x - comprido * 0.18 * pressa, y + comprido * pressa)
        pygame.draw.line(ecra, GOTA, (x, y), fim, 1)


def _neve(ecra: pygame.Surface, relogio: float, quanto: float) -> None:
    largura, altura = ecra.get_size()
    for i in range(round(240 * quanto)):
        pressa = 0.6 + (i * 37 % 100) / 120
        queda = (relogio * pressa / 7200 + i * 0.618) % 1
        x = (i * 0.7548 % 1) * largura + tinta.px(22) * sin(relogio / 900 + i)
        raio = tinta.px(1 + i % 3)
        pygame.draw.circle(ecra, FLOCO, (round(x), round(queda * (altura + 20)) - 10), raio)


@lru_cache(maxsize=32)
def _nuvem_de_po(raio: int, alfa: int) -> pygame.Surface:
    imagem = pygame.Surface((raio * 4, raio * 2), pygame.SRCALPHA)
    for i in range(6):
        parte = 1 - i / 6
        caixa = pygame.Rect(0, 0, round(raio * 4 * parte), round(raio * 2 * parte))
        caixa.center = (raio * 2, raio)
        pygame.draw.ellipse(imagem, (*PO, round(alfa * (i + 1) / 6)), caixa)
    return imagem


def _po(ecra: pygame.Surface, relogio: float, quanto: float) -> None:
    """Nuvens baixas que o vento leva, e grãos mais depressa."""
    largura, altura = ecra.get_size()
    for i in range(9):
        raio = tinta.px(60 + 14 * (i % 4))
        caminho = (relogio * (0.7 + 0.1 * (i % 5)) / 16000 + i * 0.618) % 1
        x = caminho * (largura + 8 * raio) - 4 * raio
        y = altura * (0.15 + (i * 0.7548 % 1) * 0.75) + tinta.px(14) * sin(relogio / 1700 + i)
        ecra.blit(_nuvem_de_po(raio, round(46 * quanto)), (x, y))
    for i in range(round(90 * quanto)):
        caminho = (relogio * (1 + (i * 37 % 100) / 100) / 5200 + i * 0.618) % 1
        x = caminho * (largura + 40) - 20
        y = (i * 0.7548 % 1) * altura + tinta.px(10) * sin(relogio / 420 + i)
        pygame.draw.circle(ecra, PO, (round(x), round(y)), tinta.px(1 + i % 2))


NO_CEU = {"chuva": _chuva, "neve": _neve, "seca": _po}


def cair(ecra: pygame.Surface, vida: Vida) -> None:
    """Com menos movimento fica só a cor do tempo, e não o que cai."""
    if movimento.reduzido():
        return
    for tipo, quanto in vida.ambiente.tempo.items():
        if tipo in NO_CEU:
            NO_CEU[tipo](ecra, vida.relogio, quanto)


@lru_cache(maxsize=16)
def _manto(tamanho: tuple[int, int], alfa: int) -> pygame.Surface:
    imagem = pygame.Surface(tamanho)
    imagem.fill((244, 248, 255))
    imagem.set_alpha(alfa)
    return imagem


def branquear(ecra: pygame.Surface, vida: Vida, chao: bool) -> None:
    """Neve no chão e, mais fraca, em tudo o que está em pé."""
    if quanto := vida.ambiente.tempo.get("neve", 0):
        alfa = round(16 * quanto) * (9 if chao else 2)
        ecra.blit(_manto(ecra.get_size(), alfa), (0, 0))


def bandeirinhas(ecra: pygame.Surface, disposicao: Disposicao, estado: Estado, vida: Vida) -> None:
    """Na festa do bairro, um fio de bandeiras em cada parque e em cada comércio."""
    if "festa" not in vida.ambiente.tempo:
        return
    lado = disposicao.lado
    pano = max(3, round(lado * 0.075))
    for casa, edificio in estado.edificios.items():
        if edificio.tipo not in ("parque", "comercio"):
            continue
        x, y = disposicao.meio(casa)
        meia, topo = lado * 0.46, y - lado * 0.46
        abana = 0 if movimento.reduzido() else sin(vida.relogio / 380 + sum(casa)) * lado * 0.012
        pontos = []
        for i in range(8):
            t = i / 3.5 - 1  # de -1 a 1
            pontos.append((x + meia * t, topo + lado * 0.10 * (1 - t * t) + abana * (1 - t * t)))
        pygame.draw.lines(ecra, (240, 236, 224), False, pontos, 1)
        for i, (px, py) in enumerate(pontos):
            cor = CORES_DA_FESTA[(i + sum(casa)) % 4]
            forma = [(px - pano / 2, py), (px + pano / 2, py), (px, py + pano * 1.3)]
            pygame.draw.polygon(ecra, cor, forma)
