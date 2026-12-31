"""O gráfico do fim da partida: o IDS das duas cidades, turno a turno."""

import pygame

from ecocity.interface import tema, tinta

GRELHA = (62, 84, 120)


def desenhar(ecra: pygame.Surface, rect: pygame.Rect, historia, nomes, marca=None) -> None:
    """``historia``: o IDS das duas no começo e no fim de cada turno. ``marca``: turno e cidade."""
    zona = pygame.Rect(rect.x + 34, rect.y + 8, rect.w - 34 - 92, rect.h - 30)
    ultimo = max(1, len(historia) - 1)

    def ponto(turno: int, valor: float) -> tuple[int, int]:
        return (
            round(zona.x + zona.w * turno / ultimo),
            round(zona.bottom - zona.h * max(0, min(100, valor)) / 100),
        )

    for valor in (0, 50, 100):
        y = ponto(0, valor)[1]
        tinta.rect(ecra, GRELHA, (zona.x, y, zona.w, 1))
        sitio = (zona.x - 8, y)
        tema.escrever(ecra, str(valor), sitio, 12, tema.TEXTO_FRACO, ancora="midright")
    passo = 5 if ultimo > 12 else 2
    for turno in range(0, ultimo + 1, passo):
        sitio = (ponto(turno, 0)[0], zona.bottom + 5)
        rotulo = "Turno 0" if turno == 0 else str(turno)
        tema.escrever(ecra, rotulo, sitio, 12, tema.TEXTO_FRACO, ancora="midtop")
    fins = []
    for jogador in (1, 0):  # a da pessoa por cima
        cor = tema.JOGADORES[jogador]
        pontos = [ponto(turno, par[jogador]) for turno, par in enumerate(historia)]
        if len(pontos) > 1:
            tinta.lines(ecra, cor, False, pontos, 3)
        tinta.circle(ecra, cor, pontos[-1], 5)
        fins.append([pontos[-1][1], jogador])
    fins.sort()
    if len(fins) == 2 and fins[1][0] - fins[0][0] < 17:  # os nomes não se tapam
        meio = (fins[0][0] + fins[1][0]) // 2
        fins[0][0], fins[1][0] = meio - 9, meio + 9
    for y, jogador in fins:
        cor = tema.JOGADORES[jogador]
        tema.escrever(ecra, nomes[jogador], (zona.right + 12, y), 14, cor, True, "midleft")
    if marca and marca[0] < len(historia):
        turno, jogador = marca
        centro = ponto(turno, historia[turno][jogador])
        tinta.circle(ecra, tema.DESTAQUE, centro, 8)
        tinta.circle(ecra, tema.FUNDO, centro, 4)
