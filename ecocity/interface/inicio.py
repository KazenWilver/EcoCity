"""A janela inicial: escolher um nível, jogar livremente ou ver dois agentes a jogar."""

import pygame

from ecocity.agentes.presidentes import AGENTES
from ecocity.interface import tema
from ecocity.interface.demonstracao import Escolhas
from ecocity.interface.disposicao import ALTURA, LARGURA
from ecocity.interface.estilo import estrela
from ecocity.interface.sessao import METAS, Sessao
from ecocity.nucleo.niveis import Nivel

CAIXA = pygame.Rect(0, 0, 1040, 640)
CAIXA.center = (LARGURA // 2, ALTURA // 2)
ESQUERDA = pygame.Rect(CAIXA.x + 28, CAIXA.y + 88, 520, 478)
LIVRE = pygame.Rect(ESQUERDA.right + 20, ESQUERDA.y, 444, 166)
DEMO = pygame.Rect(LIVRE.x, LIVRE.bottom + 14, LIVRE.w, ESQUERDA.bottom - LIVRE.bottom - 14)

NIVEL, JOGAR, DEMONSTRAR, AJUDA, SAIR = "jogar nível", "jogar", "demonstrar", "ajuda", "sair"
CONTINUAR, ESTUDO = "continuar", "estudo"
SEMENTE = "semente"
MAX_NIVEIS = 6  # os que cabem na lista


def _setas(rect: pygame.Rect) -> tuple[pygame.Rect, pygame.Rect]:
    esquerda = pygame.Rect(rect.x + 98, rect.y, 30, 30)
    return esquerda, pygame.Rect(rect.right - 30, rect.y, 30, 30)


def _linha(i: int) -> pygame.Rect:
    """Linha ``i`` de escolhas do lado da demonstração."""
    return pygame.Rect(DEMO.x + 18, DEMO.y + 44 + 56 * i, DEMO.w - 36, 50)


RIVAL = pygame.Rect(LIVRE.x + 18, LIVRE.y + 44, LIVRE.w - 36, 50)


def _linha_do_nivel(i: int) -> pygame.Rect:
    return pygame.Rect(ESQUERDA.x + 12, ESQUERDA.y + 42 + 48 * i, ESQUERDA.w - 24, 44)


def _dispor() -> dict[tuple, pygame.Rect]:
    """Cada botão tem por nome o que faz."""
    botoes = {("nivel", i): _linha_do_nivel(i) for i in range(MAX_NIVEIS)}
    botoes["rival", -1], botoes["rival", 1] = _setas(RIVAL)
    for i, quem in enumerate((0, 1, SEMENTE)):
        botoes[quem, -1], botoes[quem, 1] = _setas(_linha(i))
    for nome, lado in ((NIVEL, ESQUERDA), (JOGAR, LIVRE), (DEMONSTRAR, DEMO)):
        botoes[(nome,)] = pygame.Rect(lado.x + 14, lado.bottom - 54, lado.w - 28, 42)
    x, y = CAIXA.x + 28, CAIXA.bottom - 54
    for nome, largura in ((CONTINUAR, 250), (AJUDA, 200), (ESTUDO, 200), (SAIR, 130)):
        botoes[(nome,)] = pygame.Rect(x, y, largura, 38)
        x += largura + 68
    return botoes


BOTOES = _dispor()


def botao_em(posicao) -> tuple | None:
    return next((nome for nome, rect in BOTOES.items() if rect.collidepoint(posicao)), None)


def marcar(escolhas: Escolhas, botao: tuple) -> None:
    """Muda uma escolha. Os botões que começam uma partida são com a aplicação."""
    match botao:
        case ("nivel", i):
            escolhas.nivel = min(i, escolhas.quantos_niveis - 1)
        case ("rival", passo):
            escolhas.rodar_rival(passo)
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


def pedido(nivel: Nivel) -> str:
    """``Para passar: vencer e ter Rio a 65.``"""
    metas = [f"{METAS[m.area]} a {m.minimo}" for m in nivel.objectivo]
    lista = " e ".join([", ".join(metas[:-1]), metas[-1]] if len(metas) > 1 else metas)
    if nivel.equipa:
        return f"Para passar: {lista}, nas duas cidades."
    return f"Para passar: vencer e ter {lista}."


def _niveis(ecra: pygame.Surface, sessao: Sessao, escolhas: Escolhas, rato) -> None:
    x = ESQUERDA.x + 18
    tema.escrever(ecra, "Níveis", (x, ESQUERDA.y + 10), 18, negrito=True)
    niveis = list(sessao.niveis.values())
    for i, nivel in enumerate(niveis[:MAX_NIVEIS]):
        rect, marcado = BOTOES["nivel", i], i == escolhas.nivel
        fundo = tema.PAINEL_CLARO if marcado or rect.collidepoint(rato) else tema.PAINEL
        pygame.draw.rect(ecra, fundo, rect, border_radius=8)
        if marcado:
            pygame.draw.rect(ecra, tema.DESTAQUE, rect, 2, border_radius=8)
        cor = tema.DESTAQUE if marcado else tema.TEXTO
        nome = f"Em equipa: {nivel.nome}" if nivel.equipa else f"{i + 1}. {nivel.nome}"
        tema.escrever(ecra, nome, (rect.x + 14, rect.centery), 16, cor, True, "midleft")
        fim = rect.right - 42
        tema.escrever(ecra, nivel.ensina, (fim, rect.centery), 14, ancora="midright")
        tema.visto(ecra, (rect.right - 22, rect.centery), nivel.id in sessao.perfil.niveis)
    nivel, y = niveis[escolhas.nivel], ESQUERDA.y + 340
    for texto, cor in ((nivel.descricao, tema.TEXTO_FRACO), (pedido(nivel), tema.TEXTO)):
        for linha in tema.partir(texto, ESQUERDA.w - 36, 15):
            tema.escrever(ecra, linha, (x, y), 15, cor)
            y += 20
    _botao(ecra, NIVEL, f"Jogar {nivel.nome}", True, rato)


def _escolha(ecra: pygame.Surface, rect: pygame.Rect, nome, rotulo: tuple, rato) -> None:
    """Uma linha com setas: o rótulo, o que está escolhido e uma frase."""
    titulo, escolhido, frase, cor = rotulo
    antes, depois = BOTOES[nome, -1], BOTOES[nome, 1]
    tema.escrever(ecra, titulo, (rect.x, antes.centery), 15, cor, True, "midleft")
    _seta(ecra, antes, -1, rato)
    _seta(ecra, depois, 1, rato)
    meio = (antes.right + depois.x) // 2
    tema.escrever(ecra, escolhido, (meio, antes.centery), 17, tema.TEXTO, True, "center")
    posicao = (meio, antes.bottom + 1)
    tema.escrever(ecra, frase, posicao, 13, tema.TEXTO_FRACO, ancora="midtop")


def _livre(ecra: pygame.Surface, escolhas: Escolhas, rato) -> None:
    tema.escrever(ecra, "Jogo livre", (LIVRE.x + 18, LIVRE.y + 10), 18, negrito=True)
    rotulo = ("Contra", *AGENTES[escolhas.rival], tema.TEXTO)
    _escolha(ecra, RIVAL, "rival", rotulo, rato)
    _botao(ecra, JOGAR, "Jogar livre", False, rato)


def _demonstrar(ecra: pygame.Surface, escolhas: Escolhas, rato) -> None:
    texto = "Ver a IA a jogar sozinha"
    tema.escrever(ecra, texto, (DEMO.x + 18, DEMO.y + 10), 18, negrito=True)
    for j, agente in enumerate(escolhas.agentes):
        rotulo = (f"Cidade {j + 1}", *AGENTES[agente], tema.JOGADORES[j])
        _escolha(ecra, _linha(j), j, rotulo, rato)
    dica = "decide o começo; podes escrevê-la"
    rotulo = ("Semente", str(escolhas.semente), dica, tema.TEXTO)
    _escolha(ecra, _linha(2), SEMENTE, rotulo, rato)
    _botao(ecra, DEMONSTRAR, "Ver demonstração", False, rato)


def _perfil(ecra: pygame.Surface, sessao: Sessao) -> None:
    """O que ficou das outras partidas, se já houve alguma."""
    perfil = sessao.perfil
    if not perfil.partidas and not perfil.estrelas:
        return
    fim = (CAIXA.right - 28, CAIXA.y + 20)
    rect = tema.escrever(ecra, str(perfil.estrelas), fim, 20, negrito=True, ancora="topright")
    estrela(ecra, (rect.x - 18, rect.centery), 11, tema.DESTAQUE)
    vitorias = "vitória" if perfil.vitorias == 1 else "vitórias"
    texto = f"{perfil.vitorias} {vitorias} em {perfil.partidas}"
    fim = (CAIXA.right - 28, rect.bottom + 3)
    tema.escrever(ecra, texto, fim, 13, tema.TEXTO_FRACO, ancora="topright")


def desenhar(ecra: pygame.Surface, escolhas: Escolhas, rato, sessao: Sessao) -> None:
    veu = pygame.Surface(ecra.get_size(), pygame.SRCALPHA)
    veu.fill((8, 18, 21, 190))
    ecra.blit(veu, (0, 0))
    pygame.draw.rect(ecra, tema.PAINEL, CAIXA, border_radius=14)
    pygame.draw.rect(ecra, tema.CONTORNO, CAIXA, 1, border_radius=14)
    x, y = CAIXA.x + 32, CAIXA.y + 14
    tema.escrever(ecra, "EcoCity", (x, y), 32, tema.DESTAQUE, True)
    texto = "Duas cidades e um rio. Ganha a mais equilibrada."
    tema.escrever(ecra, texto, (x, y + 42), 16, tema.TEXTO_FRACO)
    _perfil(ecra, sessao)
    for lado in (ESQUERDA, LIVRE, DEMO):
        pygame.draw.rect(ecra, tema.FUNDO, lado, border_radius=10)
    _niveis(ecra, sessao, escolhas, rato)
    _livre(ecra, escolhas, rato)
    _demonstrar(ecra, escolhas, rato)
    if partida := sessao.guardada:
        nome = sessao.niveis[partida.nivel].nome if partida.nivel in sessao.niveis else "livre"
        _botao(ecra, CONTINUAR, f"Continuar: {nome}", True, rato)
    _botao(ecra, AJUDA, "Como se joga", False, rato)
    _botao(ecra, ESTUDO, "Ajudar o estudo", False, rato)
    _botao(ecra, SAIR, "Sair", False, rato)
