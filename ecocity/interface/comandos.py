"""A barra da demonstração, no lugar do menu de construção, e os botões da vista."""

import pygame

from ecocity.interface import tema, tinta
from ecocity.interface.disposicao import CENTRAR, MAIS, MENOS, MENU, PAINEIS, prender, prender_todas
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


BOTOES = prender_todas(_dispor(), "baixo")


CAIXA = prender(BOTOES[PAUSA].unionall(list(BOTOES.values())), "baixo")
DICAS = {"mais": "Aproximar", "menos": "Afastar", "centrar": "Ver a cidade", "paineis": "Painéis"}


def vista(ecra: pygame.Surface, rato, paineis_abertos: bool) -> None:
    """Os quatro botões ao lado do mapa pequeno."""
    for nome, rect in zip(DICAS, (MAIS, MENOS, CENTRAR, PAINEIS), strict=True):
        por_cima = rect.collidepoint(rato)
        tinta.vidro(ecra, tema.VIDRO_CLARO if por_cima else tema.VIDRO, rect, 6, tema.BORDA)
        x, y = rect.center
        cor = tema.TEXTO
        if nome in ("mais", "menos"):
            tinta.line(ecra, cor, (x - 5, y), (x + 5, y), 2)
            if nome == "mais":
                tinta.line(ecra, cor, (x, y - 5), (x, y + 5), 2)
        elif nome == "centrar":
            tinta.polygon(ecra, cor, [(x - 7, y), (x, y - 7), (x + 7, y)])
            tinta.rect(ecra, cor, (x - 4, y, 8, 6))
        else:
            tinta.rect(ecra, cor, (x - 8, y - 6, 16, 12), 1)
            tinta.rect(ecra, cor, (x + 2, y - 6, 6, 12), 0 if paineis_abertos else 1)
        if por_cima:
            texto = f"{DICAS[nome]} (Tab)" if nome == "paineis" else DICAS[nome]
            caixa = pygame.Rect(rect.right + 6, rect.y, tema.medir(texto, 13) + 16, rect.h)
            tinta.vidro(ecra, tema.VIDRO, caixa, 6)
            tema.escrever(ecra, texto, caixa.center, 13, ancora="center")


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
    etiqueta = pygame.Rect(BOTOES["lenta"].x, topo - 2, 90, 22)
    tinta.vidro(ecra, tema.VIDRO, etiqueta, 6)
    tema.escrever(ecra, "Velocidade", etiqueta.center, 14, tema.TEXTO_FRACO, ancora="center")
    for nome, rect in BOTOES.items():
        activo = not sessao.acabou or nome == REPETIR
        escolhido = nome == demo.velocidade or (nome == PAUSA and demo.em_pausa and activo)
        realce = escolhido or (activo and rect.collidepoint(rato))
        tinta.vidro(ecra, tema.VIDRO_CLARO if realce else tema.VIDRO, rect, 8)
        contorno = tema.DESTAQUE if escolhido else tema.CONTORNO
        tinta.rect(ecra, contorno, rect, 3 if escolhido else 1, border_radius=8)
        cor = tema.TEXTO if activo else tema.TEXTO_FRACO
        if nome in VELOCIDADES:
            tema.escrever(ecra, VELOCIDADES[nome], rect.center, 15, cor, True, "center")
            continue
        texto, tecla = rotulos[nome]
        tema.escrever(ecra, texto, (rect.centerx, rect.y + 9), 16, cor, True, "midtop")
        cor = tema.DESTAQUE if activo else tema.TEXTO_FRACO
        tema.escrever(ecra, tecla, (rect.centerx, rect.bottom - 7), 13, cor, ancora="midbottom")
