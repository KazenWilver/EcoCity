"""A janela inicial: jogar contra um agente ou ver dois agentes a jogar."""

import pygame

from ecocity.agentes.presidentes import AGENTES
from ecocity.aprendizagem.perfil import PerfilDoJogador
from ecocity.interface import tema
from ecocity.interface.demonstracao import Escolhas
from ecocity.interface.disposicao import ALTURA, LARGURA
from ecocity.interface.estilo import estrela

CAIXA = pygame.Rect(0, 0, 840, 500)
CAIXA.center = (LARGURA // 2, ALTURA // 2)
ESQUERDA = pygame.Rect(CAIXA.x + 28, CAIXA.y + 96, 378, 330)
DIREITA = ESQUERDA.move(406, 0)

JOGAR, DEMONSTRAR, AJUDA, SAIR = "jogar", "demonstrar", "ajuda", "sair"
ESTUDO = "estudo"
SEMENTE = "semente"


def _linha(i: int) -> pygame.Rect:
    """Linha ``i`` de escolhas do lado da demonstração."""
    return pygame.Rect(DIREITA.x + 18, DIREITA.y + 48 + 68 * i, DIREITA.w - 36, 58)


def _setas(rect: pygame.Rect) -> tuple[pygame.Rect, pygame.Rect]:
    esquerda = pygame.Rect(rect.x + 88, rect.y + 6, 32, 32)
    return esquerda, pygame.Rect(rect.right - 32, rect.y + 6, 32, 32)


def _dispor() -> dict[tuple, pygame.Rect]:
    """Cada botão tem por nome o que faz."""
    botoes = {
        ("rival", agente): pygame.Rect(
            ESQUERDA.x + 14, ESQUERDA.y + 42 + 45 * i, ESQUERDA.w - 28, 41
        )
        for i, agente in enumerate(AGENTES)
    }
    for i, quem in enumerate((0, 1, SEMENTE)):
        antes, depois = _setas(_linha(i))
        botoes[quem, -1], botoes[quem, 1] = antes, depois
    for nome, lado in ((JOGAR, ESQUERDA), (DEMONSTRAR, DIREITA)):
        botoes[(nome,)] = pygame.Rect(lado.x + 14, lado.bottom - 60, lado.w - 28, 46)
    y = CAIXA.bottom - 54
    botoes[(AJUDA,)] = pygame.Rect(CAIXA.x + 28, y, 140, 34)
    botoes[(ESTUDO,)] = pygame.Rect(CAIXA.centerx - 95, y, 190, 34)
    botoes[(SAIR,)] = pygame.Rect(CAIXA.right - 28 - 140, y, 140, 34)
    return botoes


BOTOES = _dispor()


def botao_em(posicao) -> tuple | None:
    return next((nome for nome, rect in BOTOES.items() if rect.collidepoint(posicao)), None)


def marcar(escolhas: Escolhas, botao: tuple) -> None:
    """Muda uma escolha. Os botões que começam uma partida são com a aplicação."""
    match botao:
        case ("rival", agente):
            escolhas.rival = agente
        case ("semente", passo):
            escolhas.somar_semente(passo)
        case (int(cidade), passo):
            escolhas.rodar_agente(cidade, passo)


def _seta(ecra: pygame.Surface, rect: pygame.Rect, sentido: int, rato) -> None:
    cor = tema.CONTORNO if rect.collidepoint(rato) else tema.PAINEL_CLARO
    pygame.draw.rect(ecra, cor, rect, border_radius=6)
    x, y = rect.center
    pontos = [(x + 6 * sentido, y), (x - 5 * sentido, y - 7), (x - 5 * sentido, y + 7)]
    pygame.draw.polygon(ecra, tema.TEXTO, pontos)


def _botao(ecra: pygame.Surface, nome: str, texto: str, principal: bool, rato) -> None:
    rect = BOTOES[(nome,)]
    cor = tema.DESTAQUE if principal else tema.PAINEL_CLARO
    if rect.collidepoint(rato):
        cor = tema.misturar(cor, (255, 255, 255), 0.25)
    pygame.draw.rect(ecra, cor, rect, border_radius=8)
    letra = tema.FUNDO if principal else tema.TEXTO
    tema.escrever(ecra, texto, rect.center, 18 if principal else 15, letra, True, "center")


def _jogar(ecra: pygame.Surface, escolhas: Escolhas, rato) -> None:
    tema.escrever(ecra, "Jogar contra", (ESQUERDA.x + 18, ESQUERDA.y + 12), 18, negrito=True)
    for agente, (nome, frase) in AGENTES.items():
        rect, marcado = BOTOES["rival", agente], agente == escolhas.rival
        fundo = tema.PAINEL_CLARO if marcado or rect.collidepoint(rato) else tema.FUNDO
        pygame.draw.rect(ecra, fundo, rect, border_radius=8)
        if marcado:
            pygame.draw.rect(ecra, tema.DESTAQUE, rect, 2, border_radius=8)
        cor = tema.DESTAQUE if marcado else tema.TEXTO
        tema.escrever(ecra, nome, (rect.x + 14, rect.centery), 16, cor, True, "midleft")
        fim = (rect.right - 14, rect.centery)
        tema.escrever(ecra, frase, fim, 14, tema.TEXTO_FRACO, ancora="midright")
    _botao(ecra, JOGAR, "Jogar", True, rato)


def _demonstrar(ecra: pygame.Surface, escolhas: Escolhas, rato) -> None:
    texto = "Ver a IA a jogar sozinha"
    tema.escrever(ecra, texto, (DIREITA.x + 18, DIREITA.y + 12), 18, negrito=True)
    linhas = [
        (f"Cidade {j + 1}", *AGENTES[agente], tema.JOGADORES[j])
        for j, agente in enumerate(escolhas.agentes)
    ]
    dica = "decide o começo; podes escrevê-la"
    linhas.append(("Semente", str(escolhas.semente), dica, tema.TEXTO))
    for i, (rotulo, escolhido, frase, cor) in enumerate(linhas):
        rect = _linha(i)
        antes, depois = _setas(rect)
        tema.escrever(ecra, rotulo, (rect.x, antes.centery), 15, cor, True, "midleft")
        _seta(ecra, antes, -1, rato)
        _seta(ecra, depois, 1, rato)
        meio = (antes.right + depois.x) // 2
        tema.escrever(ecra, escolhido, (meio, antes.centery), 17, tema.TEXTO, True, "center")
        posicao = (meio, antes.bottom + 2)
        tema.escrever(ecra, frase, posicao, 13, tema.TEXTO_FRACO, ancora="midtop")
    _botao(ecra, DEMONSTRAR, "Ver demonstração", True, rato)


def _perfil(ecra: pygame.Surface, perfil: PerfilDoJogador) -> None:
    """O que ficou das outras partidas, se já houve alguma."""
    if not perfil.partidas and not perfil.estrelas:
        return
    fim = (CAIXA.right - 28, CAIXA.y + 24)
    rect = tema.escrever(ecra, str(perfil.estrelas), fim, 20, negrito=True, ancora="topright")
    estrela(ecra, (rect.x - 18, rect.centery), 11, tema.DESTAQUE)
    vitorias = "vitória" if perfil.vitorias == 1 else "vitórias"
    texto = f"{perfil.vitorias} {vitorias} em {perfil.partidas}"
    fim = (CAIXA.right - 28, rect.bottom + 3)
    tema.escrever(ecra, texto, fim, 13, tema.TEXTO_FRACO, ancora="topright")


def desenhar(ecra: pygame.Surface, escolhas: Escolhas, rato, perfil: PerfilDoJogador) -> None:
    veu = pygame.Surface(ecra.get_size(), pygame.SRCALPHA)
    veu.fill((8, 18, 21, 190))
    ecra.blit(veu, (0, 0))
    pygame.draw.rect(ecra, tema.PAINEL, CAIXA, border_radius=14)
    pygame.draw.rect(ecra, tema.CONTORNO, CAIXA, 1, border_radius=14)
    x, y = CAIXA.centerx, CAIXA.y + 18
    tema.escrever(ecra, "EcoCity", (x, y), 32, tema.DESTAQUE, True, "midtop")
    texto = "Duas cidades e um rio. Ganha a mais equilibrada."
    tema.escrever(ecra, texto, (x, y + 44), 16, tema.TEXTO_FRACO, ancora="midtop")
    _perfil(ecra, perfil)
    for lado in (ESQUERDA, DIREITA):
        pygame.draw.rect(ecra, tema.FUNDO, lado, border_radius=10)
    _jogar(ecra, escolhas, rato)
    _demonstrar(ecra, escolhas, rato)
    _botao(ecra, AJUDA, "Como se joga", False, rato)
    _botao(ecra, ESTUDO, "Ajudar o estudo", False, rato)
    _botao(ecra, SAIR, "Sair", False, rato)
