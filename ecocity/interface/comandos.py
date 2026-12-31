"""A barra da demonstração, no lugar do menu de construção."""

import pygame

from ecocity.interface import tema
from ecocity.interface.disposicao import MENU
from ecocity.interface.sessao import Sessao

PAUSA, PASSO, REPETIR = "pausa", "passo", "repetir"
VELOCIDADES = {"lenta": "Lenta", "normal": "Normal", "rapida": "Rápida"}


def _dispor() -> dict[str, pygame.Rect]:
    larguras = {PAUSA: 210, PASSO: 210, **dict.fromkeys(VELOCIDADES, 110), REPETIR: 210}
    rects, x = {}, MENU.x
    for nome, largura in larguras.items():
        rects[nome] = pygame.Rect(x, MENU.y + 30, largura, 56)
        # As três velocidades ficam juntas: são uma só escolha.
        x += largura + (4 if nome in ("lenta", "normal") else 24)
    return rects


BOTOES = _dispor()


def botao_em(posicao) -> str | None:
    return next((nome for nome, rect in BOTOES.items() if rect.collidepoint(posicao)), None)


def carregar_em(sessao: Sessao, botao: str) -> None:
    if botao == PAUSA:
        sessao.alternar_pausa()
    elif botao == PASSO:
        sessao.uma_jogada()
    elif botao == REPETIR:
        sessao.repetir()
    else:
        sessao.mudar_velocidade(botao)


def desenhar(ecra: pygame.Surface, sessao: Sessao, rato) -> None:
    demo = sessao.demo
    rotulos = {
        PAUSA: ("Continuar" if demo.em_pausa else "Pausa", "Espaço"),
        PASSO: ("Uma jogada", "seta direita"),
        REPETIR: ("Repetir partida", f"semente {sessao.semente}"),
    }
    topo = MENU.y + 6
    tema.escrever(ecra, "Velocidade", (BOTOES["lenta"].x, topo), 14, tema.TEXTO_FRACO)
    for nome, rect in BOTOES.items():
        activo = not sessao.acabou or nome == REPETIR
        escolhido = nome == demo.velocidade or (nome == PAUSA and demo.em_pausa and activo)
        realce = escolhido or (activo and rect.collidepoint(rato))
        pygame.draw.rect(ecra, tema.PAINEL_CLARO if realce else tema.PAINEL, rect, border_radius=8)
        contorno = tema.DESTAQUE if escolhido else tema.CONTORNO
        pygame.draw.rect(ecra, contorno, rect, 3 if escolhido else 1, border_radius=8)
        cor = tema.TEXTO if activo else tema.TEXTO_FRACO
        if nome in VELOCIDADES:
            tema.escrever(ecra, VELOCIDADES[nome], rect.center, 15, cor, True, "center")
            continue
        texto, tecla = rotulos[nome]
        tema.escrever(ecra, texto, (rect.centerx, rect.y + 9), 16, cor, True, "midtop")
        cor = tema.DESTAQUE if activo else tema.TEXTO_FRACO
        tema.escrever(ecra, tecla, (rect.centerx, rect.bottom - 7), 13, cor, ancora="midbottom")
