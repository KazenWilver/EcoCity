"""O ecrã de opções. Cada mudança vale logo e fica guardada no perfil."""

import pygame

from ecocity.aprendizagem.perfil import PerfilDoJogador
from ecocity.interface import conselheiros, movimento, sprites, tema, tinta
from ecocity.interface.janelas import CAIXA, desenhar_caixa, prender_todas
from ecocity.interface.som import Som

CONSELHEIRO, VOLUME, VELOCIDADE = "conselheiro", "volume", "velocidade"
LETRA, MOVIMENTO, FECHAR = "letra", "movimento", "fechar"

PASSO_DO_VOLUME = 25
VELOCIDADES = {"calma": 1500, "normal": 700, "rapida": 150}  # ms antes de o rival jogar
NOMES_DAS_VELOCIDADES = {"calma": "Calma", "normal": "Normal", "rapida": "Rápida"}
TITULOS = {
    CONSELHEIRO: ("Conselhos de", "quem te ajuda quando carregas em F4"),
    VOLUME: ("Volume", "dos sons do jogo"),
    VELOCIDADE: ("Rival", "quanto espera antes de jogar"),
    LETRA: ("Letra", "o tamanho do texto mais pequeno"),
    MOVIMENTO: ("Movimento", "números a correr, textos a subir e transições"),
}


def _linha(i: int) -> pygame.Rect:
    return pygame.Rect(CAIXA.x + 48, CAIXA.y + 96 + 84 * i, CAIXA.w - 96, 72)


def _dispor() -> dict[tuple, pygame.Rect]:
    botoes = {}
    for i, nome in enumerate(TITULOS):
        linha = _linha(i)
        for passo, x in ((-1, linha.x + 170), (1, linha.right - 40)):
            botoes[nome, passo] = pygame.Rect(x, linha.y + 8, 40, 36)
    botoes[(FECHAR,)] = pygame.Rect(CAIXA.centerx - 100, CAIXA.bottom - 66, 200, 46)
    return botoes


BOTOES = prender_todas(_dispor(), "meio")


def botao_em(posicao) -> tuple | None:
    return next((nome for nome, rect in BOTOES.items() if rect.collidepoint(posicao)), None)


def _rodar(valores: list, actual, passo: int):
    i = valores.index(actual) if actual in valores else 0
    return valores[(i + passo) % len(valores)]


def mudar(perfil: PerfilDoJogador, nome: str, passo: int) -> None:
    if nome == CONSELHEIRO:
        perfil.conselheiro = _rodar(list(conselheiros.FIGURAS), perfil.conselheiro, passo)
    elif nome == VOLUME:
        perfil.volume = max(0, min(100, perfil.volume + PASSO_DO_VOLUME * passo))
        perfil.som = perfil.volume > 0
    elif nome == VELOCIDADE:
        perfil.velocidade = _rodar(list(VELOCIDADES), perfil.velocidade, passo)
    elif nome == LETRA:
        perfil.letra_grande = not perfil.letra_grande
    elif nome == MOVIMENTO:
        perfil.menos_movimento = not perfil.menos_movimento
    perfil.guardar()


def aplicar(perfil: PerfilDoJogador, som: Som | None, animar: bool) -> None:
    """Põe o jogo como o perfil pede. ``animar``: há uma janela a contar o tempo."""
    conselheiros.escolher(perfil.conselheiro)
    tema.aumentar_letra(perfil.letra_grande)
    movimento.ligar(animar and not perfil.menos_movimento)
    if som:
        som.ligado = perfil.som
        som.mudar_volume(perfil.volume)


def _valor(perfil: PerfilDoJogador, nome: str) -> str:
    return {
        CONSELHEIRO: conselheiros.FIGURAS.get(perfil.conselheiro, conselheiros.WILLFREDY).nome,
        VOLUME: f"{perfil.volume} %" if perfil.som else "Sem som",
        VELOCIDADE: NOMES_DAS_VELOCIDADES.get(perfil.velocidade, "Normal"),
        LETRA: "Grande" if perfil.letra_grande else "Normal",
        MOVIMENTO: "Reduzido" if perfil.menos_movimento else "Completo",
    }[nome]


def desenhar(ecra: pygame.Surface, perfil: PerfilDoJogador, rato) -> None:
    desenhar_caixa(ecra, "Opções")
    for i, (nome, (titulo, frase)) in enumerate(TITULOS.items()):
        linha = _linha(i)
        tema.escrever(ecra, titulo, (linha.x, linha.y + 26), 18, negrito=True, ancora="midleft")
        antes, depois = BOTOES[nome, -1], BOTOES[nome, 1]
        tema.seta(ecra, antes, -1, rato)
        tema.seta(ecra, depois, 1, rato)
        meio = (antes.right + depois.x) // 2
        texto = _valor(perfil, nome)
        if nome == CONSELHEIRO:
            largura = tema.medir(texto, 20, True)
            figura = sprites.icone(perfil.conselheiro, tinta.px(58))
            tinta.blit(ecra, figura, True, center=(meio - largura // 2 - 30, antes.centery - 4))
        tema.escrever(ecra, texto, (meio, antes.centery), 20, tema.DESTAQUE, True, "center")
        baixo = (meio, antes.bottom + 5)
        tema.escrever(ecra, frase, baixo, 13, tema.TEXTO_FRACO, ancora="midtop")
    rect = BOTOES[(FECHAR,)]
    cor = tema.botao(ecra, rect, rect.collidepoint(rato), True, 10)
    tema.escrever(ecra, "Está bom assim", rect.center, 18, cor, True, "center")
