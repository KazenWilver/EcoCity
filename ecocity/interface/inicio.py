"""A janela inicial: escolher um nível, jogar livremente ou ver dois agentes a jogar.

Fica de um lado do ecrã. Do outro vê-se uma cidade viva, que dois agentes vão construindo.
"""

import pygame

from ecocity.agentes.presidentes import AGENTES
from ecocity.interface import livre, sprites, tema, tinta
from ecocity.interface.demonstracao import Escolhas
from ecocity.interface.disposicao import ALTURA, LARGURA, prender, prender_todas
from ecocity.interface.estilo import estrela
from ecocity.interface.nomes import METAS
from ecocity.interface.sessao import Sessao
from ecocity.nucleo.niveis import Nivel

CAIXA = pygame.Rect(40, 34, 560, 652)
CORPO = pygame.Rect(CAIXA.x + 20, CAIXA.y + 148, CAIXA.w - 40, 398)
LEGENDA = pygame.Rect(LARGURA - 440, ALTURA - 58, 400, 34)

NIVEL, JOGAR, DEMONSTRAR, AJUDA, SAIR = "jogar nível", "jogar", "demonstrar", "ajuda", "sair"
CONTINUAR, ESTUDO, OPCOES = "continuar", "estudo", "opcoes"
SEMENTE, TAMANHO, SEPARADOR = "semente", "tamanho", "separador"
TURNOS, DIFICULDADE, TEMPO = "turnos", "dificuldade", "tempo"
SEMENTE_DEMO = "semente da demonstração"  # a mesma escolha, noutro sítio
SEPARADORES = {"niveis": "Níveis", "livre": "Jogo livre", "demo": "Ver a IA jogar"}
# O que só se vê em cada separador. O resto está sempre à vista.
DE_CADA_UM = {
    "niveis": ("nivel", NIVEL),
    "livre": ("rival", DIFICULDADE, TAMANHO, TURNOS, TEMPO, SEMENTE, JOGAR),
    "demo": (0, 1, SEMENTE_DEMO, DEMONSTRAR),
}
MAX_NIVEIS = 6  # os que cabem na lista
ICONES = ("habitacao", "paragem", "industria", "eta", "escola", "parque")


def _linha(i: int) -> pygame.Rect:
    """Linha ``i`` das escolhas com setas."""
    return pygame.Rect(CORPO.x + 18, CORPO.y + 58 + 74 * i, CORPO.w - 36, 56)


def _linha_do_livre(i: int) -> pygame.Rect:
    """São seis escolhas: ficam mais juntas."""
    return pygame.Rect(CORPO.x + 18, CORPO.y + 10 + 54 * i, CORPO.w - 36, 50)


def _dispor() -> dict[tuple, pygame.Rect]:
    """Cada botão tem por nome o que faz."""
    botoes = {
        ("nivel", i): pygame.Rect(CORPO.x + 10, CORPO.y + 10 + 42 * i, CORPO.w - 20, 39)
        for i in range(MAX_NIVEIS)
    }
    linhas = {nome: _linha(i) for i, nome in enumerate((0, 1, SEMENTE_DEMO))}
    linhas |= {nome: _linha_do_livre(i) for i, nome in enumerate(DE_CADA_UM["livre"][:-1])}
    for nome, linha in linhas.items():
        botoes[nome, -1] = pygame.Rect(linha.x + 104, linha.y, 32, 32)
        botoes[nome, 1] = pygame.Rect(linha.right - 32, linha.y, 32, 32)
    for nome in (NIVEL, JOGAR, DEMONSTRAR):
        botoes[(nome,)] = pygame.Rect(CORPO.x + 12, CORPO.bottom - 56, CORPO.w - 24, 44)
    largura = CORPO.w // 3
    for i, nome in enumerate(SEPARADORES):
        botoes[SEPARADOR, nome] = pygame.Rect(CORPO.x + largura * i, CORPO.y - 38, largura - 4, 38)
    botoes[(CONTINUAR,)] = pygame.Rect(CORPO.x, CORPO.bottom + 10, CORPO.w, 38)
    x = CORPO.x
    for nome, largura in ((AJUDA, 142), (OPCOES, 104), (ESTUDO, 150), (SAIR, 100)):
        botoes[(nome,)] = pygame.Rect(x, CAIXA.bottom - 44, largura, 32)
        x += largura + 8
    return botoes


BOTOES = prender_todas(_dispor(), "meio")
prender(CAIXA, "meio")
prender(CORPO, "meio")
prender(LEGENDA, "direita", "baixo")


def a_vista(nome: tuple, separador: str) -> bool:
    return all(nome[0] not in nomes for nomes in DE_CADA_UM.values()) or (
        nome[0] in DE_CADA_UM[separador]
    )


def botao_em(posicao, separador: str) -> tuple | None:
    """Os três separadores partilham o mesmo sítio: só conta o que está aberto."""
    por_baixo = (nome for nome, rect in BOTOES.items() if rect.collidepoint(posicao))
    return next((nome for nome in por_baixo if a_vista(nome, separador)), None)


def marcar(escolhas: Escolhas, botao: tuple) -> None:
    """Muda uma escolha. Os botões que começam uma partida são com a aplicação."""
    match botao:
        case ("separador", nome):
            escolhas.separador = nome
        case ("nivel", i):
            escolhas.nivel = min(i, escolhas.quantos_niveis - 1)
        case ("rival", passo):
            escolhas.rodar_rival(passo)
        case ("tamanho" | "turnos" | "dificuldade" | "tempo" as nome, passo):
            escolhas.rodar(nome, passo)
        case ("semente" | "semente da demonstração", passo):
            escolhas.somar_semente(passo)
        case (int(cidade), passo):
            escolhas.rodar_agente(cidade, passo)


def _botao(ecra: pygame.Surface, nome: str, texto: str, principal: bool, rato) -> None:
    rect = BOTOES[(nome,)]
    letra = tema.botao(ecra, rect, rect.collidepoint(rato), principal, 10)
    tema.escrever(ecra, texto, rect.center, 18 if principal else 15, letra, True, "center")


def pedido(nivel: Nivel) -> str:
    """``Para passar: vencer e ter Rio a 65.``"""
    metas = [f"{METAS[m.area]} a {m.minimo}" for m in nivel.objectivo]
    lista = " e ".join([", ".join(metas[:-1]), metas[-1]] if len(metas) > 1 else metas)
    if nivel.equipa:
        return f"Para passar: {lista}, nas duas cidades."
    return f"Para passar: vencer e ter {lista}."


def _niveis(ecra: pygame.Surface, sessao: Sessao, escolhas: Escolhas, rato) -> None:
    x = CORPO.x + 18
    niveis = list(sessao.niveis.values())
    for i, nivel in enumerate(niveis[:MAX_NIVEIS]):
        rect, marcado = BOTOES["nivel", i], i == escolhas.nivel
        tema.painel(ecra, rect, 10)
        if marcado or rect.collidepoint(rato):
            tema.botao(ecra, rect, raio=10)
        if marcado:
            tinta.rect(ecra, tema.DESTAQUE, rect, 2, border_radius=8)
        imagem = sprites.icone(ICONES[i], tinta.px(38))
        tinta.blit(ecra, imagem, True, center=(rect.x + 28, rect.centery))
        cor = tema.DESTAQUE if marcado else tema.TEXTO
        nome = f"Em equipa: {nivel.nome}" if nivel.equipa else f"{i + 1}. {nivel.nome}"
        tema.escrever(ecra, nome, (rect.x + 54, rect.centery), 16, cor, True, "midleft")
        fim = rect.right - 68
        tema.escrever(ecra, nivel.ensina, (fim, rect.centery), 13, ancora="midright")
        ganhas = sessao.perfil.estrelas_do_nivel(nivel.id)
        for j in range(3):
            cor = tema.DESTAQUE if j < ganhas else tema.CONTORNO
            estrela(ecra, (rect.right - 50 + 18 * j, rect.centery), 8, cor)
    nivel, y = niveis[escolhas.nivel], CORPO.y + 264
    for texto, cor in ((nivel.descricao, tema.TEXTO_FRACO), (pedido(nivel), tema.TEXTO)):
        for linha in tema.partir(texto, CORPO.w - 36, 14):
            tema.escrever(ecra, linha, (x, y), 14, cor)
            y += 18
    if melhor := sessao.perfil.melhor_ids(nivel.id):
        texto = f"O teu melhor aqui: IDS {tema.numero(melhor)}."
        tema.escrever(ecra, texto, (x, y), 14, tema.DESTAQUE)
    _botao(ecra, NIVEL, f"Jogar {nivel.nome}", True, rato)


def _escolha(ecra: pygame.Surface, nome, rotulo: tuple, rato) -> None:
    """Uma linha com setas: o rótulo, o que está escolhido e uma frase."""
    titulo, escolhido, frase, cor = rotulo
    antes, depois = BOTOES[nome, -1], BOTOES[nome, 1]
    tema.escrever(ecra, titulo, (CORPO.x + 18, antes.centery), 15, cor, True, "midleft")
    tema.seta(ecra, antes, -1, rato)
    tema.seta(ecra, depois, 1, rato)
    meio = (antes.right + depois.x) // 2
    tema.escrever(ecra, escolhido, (meio, antes.centery), 17, tema.TEXTO, True, "center")
    posicao = (meio, antes.bottom + 1)
    tema.escrever(ecra, frase, posicao, 13, tema.TEXTO_FRACO, ancora="midtop")


def _semente(ecra: pygame.Surface, escolhas: Escolhas, nome: str, rato) -> None:
    dica = "decide o começo; podes escrevê-la"
    rotulo = ("Semente", str(escolhas.semente), dica, tema.TEXTO)
    _escolha(ecra, nome, rotulo, rato)


def _livre(ecra: pygame.Surface, sessao: Sessao, escolhas: Escolhas, rato) -> None:
    tamanho = sessao.regras_do_jogo["tamanhos"][escolhas.tamanho]
    dificuldade = livre.DIFICULDADES[escolhas.dificuldade]
    if escolhas.rival not in livre.COM_FORCA:
        dificuldade = ("Fixa", "este rival joga sempre da mesma maneira")
    linhas = {
        "rival": ("Contra", *AGENTES[escolhas.rival]),
        DIFICULDADE: ("Dificuldade", *dificuldade),
        TAMANHO: ("Cidade", tamanho["nome"], tamanho["texto"]),
        TURNOS: ("Turnos", str(escolhas.turnos), "no fim, ganha quem tiver o maior IDS"),
        TEMPO: ("Tempo", *livre.TEMPOS[escolhas.tempo]),
    }
    for nome, rotulo in linhas.items():
        _escolha(ecra, nome, (*rotulo, tema.TEXTO), rato)
    _semente(ecra, escolhas, SEMENTE, rato)
    _botao(ecra, JOGAR, "Jogar livre", True, rato)


def _demonstrar(ecra: pygame.Surface, escolhas: Escolhas, rato) -> None:
    texto = "Dois agentes jogam sozinhos e vês cada decisão."
    tema.escrever(ecra, texto, (CORPO.x + 18, CORPO.y + 18), 14, tema.TEXTO_FRACO)
    for j, agente in enumerate(escolhas.agentes):
        rotulo = (f"Cidade {j + 1}", *AGENTES[agente], tema.JOGADORES[j])
        _escolha(ecra, j, rotulo, rato)
    _semente(ecra, escolhas, SEMENTE_DEMO, rato)
    _botao(ecra, DEMONSTRAR, "Ver demonstração", True, rato)


def _separadores(ecra: pygame.Surface, escolhas: Escolhas, rato) -> None:
    for nome, texto in SEPARADORES.items():
        rect, aberto = BOTOES[SEPARADOR, nome], nome == escolhas.separador
        cor = tema.FUNDO if aberto else tema.PAINEL
        if not aberto and rect.collidepoint(rato):
            cor = tema.PAINEL_CLARO
        tinta.rect(ecra, cor, rect, border_radius=8)
        if aberto:  # a parte de baixo junta-se ao corpo
            tinta.rect(ecra, cor, (rect.x, rect.bottom - 10, rect.w, 14))
            tinta.rect(ecra, tema.DESTAQUE, (rect.x + 12, rect.y + 2, rect.w - 24, 3))
        cor = tema.TEXTO if aberto else tema.TEXTO_FRACO
        tema.escrever(ecra, texto, rect.center, 16, cor, True, "center")


def _perfil(ecra: pygame.Surface, sessao: Sessao) -> None:
    """O que ficou das outras partidas, se já houve alguma."""
    perfil = sessao.perfil
    if not perfil.partidas and not perfil.estrelas:
        return
    fim = (CORPO.right, CAIXA.y + 24)
    rect = tema.escrever(ecra, str(perfil.estrelas), fim, 20, negrito=True, ancora="topright")
    estrela(ecra, (rect.x - 18, rect.centery), 11, tema.DESTAQUE)
    vitorias = "vitória" if perfil.vitorias == 1 else "vitórias"
    texto = f"{perfil.vitorias} {vitorias} em {perfil.partidas}"
    fim = (CORPO.right, rect.bottom + 3)
    tema.escrever(ecra, texto, fim, 13, tema.TEXTO_FRACO, ancora="topright")


def desenhar(ecra: pygame.Surface, escolhas: Escolhas, rato, sessao: Sessao) -> None:
    tema.painel(ecra, CAIXA, 20)
    x, y = CORPO.x, CAIXA.y + 14
    tema.escrever(ecra, "EcoCity", (x, y), 44, tema.DESTAQUE, True)
    texto = "Duas cidades e um rio. Ganha a mais equilibrada."
    tema.escrever(ecra, texto, (x, y + 56), 16, tema.TEXTO_FRACO)
    _perfil(ecra, sessao)
    _separadores(ecra, escolhas, rato)
    tinta.rect(ecra, tema.FUNDO, CORPO, border_radius=10)
    if escolhas.separador == "niveis":
        _niveis(ecra, sessao, escolhas, rato)
    elif escolhas.separador == "livre":
        _livre(ecra, sessao, escolhas, rato)
    else:
        _demonstrar(ecra, escolhas, rato)
    if partida := sessao.guardada:
        nome = sessao.niveis[partida.nivel].nome if partida.nivel in sessao.niveis else "livre"
        _botao(ecra, CONTINUAR, f"Continuar a partida: {nome}", True, rato)
    _botao(ecra, AJUDA, "Como se joga", False, rato)
    _botao(ecra, OPCOES, "Opções", False, rato)
    _botao(ecra, ESTUDO, "Ajudar o estudo", False, rato)
    _botao(ecra, SAIR, "Sair", False, rato)


def legenda(ecra: pygame.Surface, montra: Sessao) -> None:
    """Diz o que é a cidade que se vê por trás."""
    ids = "  ·  ".join(
        f"{nome} {tema.numero(resumo.ids)}"
        for nome, resumo in zip(montra.nomes.titulos, montra.resumos, strict=True)
    )
    texto = f"Ao vivo, turno {montra.estado.turno}:  {ids}"
    caixa = LEGENDA.copy()
    caixa.w = tema.medir(texto, 14) + 28
    caixa.right = LEGENDA.right
    tema.painel(ecra, caixa, 10)
    tema.escrever(ecra, texto, caixa.center, 14, ancora="center")
