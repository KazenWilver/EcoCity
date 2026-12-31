"""Janelas por cima do jogo: ajuda e fim da partida."""

import pygame

from ecocity.interface import tema
from ecocity.interface.disposicao import ALTURA, LARGURA
from ecocity.interface.sessao import HUMANO, RIVAL, Sessao

CAIXA = pygame.Rect(0, 0, 640, 440)
CAIXA.center = (LARGURA // 2, ALTURA // 2)

JOGAR = "jogar"
RECOMECAR = "recomecar"
SAIR = "sair"


def _botao(centro_x: int, largura: int = 200) -> pygame.Rect:
    rect = pygame.Rect(0, 0, largura, 46)
    rect.midbottom = (centro_x, CAIXA.bottom - 24)
    return rect


BOTOES_AJUDA = {JOGAR: _botao(CAIXA.centerx)}
BOTOES_FIM = {RECOMECAR: _botao(CAIXA.centerx - 115), SAIR: _botao(CAIXA.centerx + 115)}
ROTULOS = {JOGAR: "Jogar", RECOMECAR: "Jogar de novo", SAIR: "Sair"}


def botao_em(botoes: dict[str, pygame.Rect], posicao) -> str | None:
    return next((nome for nome, rect in botoes.items() if rect.collidepoint(posicao)), None)


def _caixa(ecra: pygame.Surface, titulo: str, botoes: dict[str, pygame.Rect], rato) -> None:
    veu = pygame.Surface(ecra.get_size(), pygame.SRCALPHA)
    veu.fill((8, 18, 21, 170))
    ecra.blit(veu, (0, 0))
    pygame.draw.rect(ecra, tema.PAINEL, CAIXA, border_radius=14)
    pygame.draw.rect(ecra, tema.CONTORNO, CAIXA, 1, border_radius=14)
    posicao = (CAIXA.centerx, CAIXA.y + 24)
    tema.escrever(ecra, titulo, posicao, 28, tema.DESTAQUE, True, "midtop")
    for i, (nome, rect) in enumerate(botoes.items()):
        principal = i == 0
        cor = tema.DESTAQUE if principal else tema.PAINEL_CLARO
        if rect.collidepoint(rato):
            cor = tema.misturar(cor, (255, 255, 255), 0.25)
        pygame.draw.rect(ecra, cor, rect, border_radius=8)
        letra = tema.FUNDO if principal else tema.TEXTO
        tema.escrever(ecra, ROTULOS[nome], rect.center, 18, letra, True, "center")


def ajuda(ecra: pygame.Surface, sessao: Sessao, rato) -> None:
    _caixa(ecra, "Constrói uma cidade equilibrada", BOTOES_AJUDA, rato)
    turnos = sessao.regras.turnos
    falencia = sessao.regras["economia"]["turnos_falencia"]
    y = CAIXA.y + 78
    for titulo, texto in (
        (
            "Em cada turno",
            "Escolhe um edifício em baixo e clica numa casa em destaque. Também podes poupar.",
        ),
        (
            "Para ganhar",
            f"Ao fim de {turnos} turnos, ganha a cidade com o maior IDS. "
            "A pior das seis áreas pesa mais, por isso não esqueças nenhuma.",
        ),
        (
            "Para não perder",
            f"Evita {falencia} turnos seguidos com saldo negativo. "
            "Cuida do rio: se morrer, perdem as duas cidades.",
        ),
        (
            "Para começar",
            "Sem habitações ninguém vive na cidade, e o IDS fica a zero. "
            "Clica numa habitação para ver o que falta a quem lá vive.",
        ),
    ):
        tema.escrever(ecra, titulo, (CAIXA.x + 36, y), 17, negrito=True)
        for linha in tema.partir(texto, CAIXA.w - 72, 16):
            y += 21
            tema.escrever(ecra, linha, (CAIXA.x + 36, y), 16, tema.TEXTO_FRACO)
        y += 31


def fim(ecra: pygame.Surface, sessao: Sessao, rato) -> None:
    desfecho = sessao.desfecho()
    _caixa(ecra, desfecho.titulo, BOTOES_FIM, rato)
    y = CAIXA.y + 78
    for linha in tema.partir(desfecho.explicacao, CAIXA.w - 72, 17):
        tema.escrever(ecra, linha, (CAIXA.centerx, y), 17, ancora="midtop")
        y += 24
    for jogador, nome, x in (
        (HUMANO, "A tua cidade", CAIXA.centerx - 130),
        (RIVAL, "Rival", CAIXA.centerx + 130),
    ):
        cor = tema.JOGADORES[jogador]
        tema.escrever(ecra, nome, (x, CAIXA.y + 150), 18, cor, True, "midtop")
        ids = tema.numero(sessao.resumos[jogador].ids)
        tema.escrever(ecra, ids, (x, CAIXA.y + 176), 52, negrito=True, ancora="midtop")
        saldo = tema.moedas(sessao.estado.cidades[jogador].saldo)
        tema.escrever(ecra, saldo, (x, CAIXA.y + 246), 16, tema.TEXTO_FRACO, ancora="midtop")
    rio = f"Turno {sessao.estado.turno} · rio a {tema.numero(sessao.estado.rio)}"
    tema.escrever(ecra, rio, (CAIXA.centerx, CAIXA.y + 296), 16, tema.TEXTO_FRACO, ancora="midtop")
