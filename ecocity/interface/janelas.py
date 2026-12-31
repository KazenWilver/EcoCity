"""Janelas por cima do jogo: ajuda, começo do nível, pausa e fim da partida."""

from math import sin

import pygame

from ecocity.interface import balanco, grafico, tema, tinta
from ecocity.interface.conselheiros import actual
from ecocity.interface.disposicao import ALTURA, LARGURA, prender, prender_todas
from ecocity.interface.estilo import estrela
from ecocity.interface.inicio import pedido
from ecocity.interface.nomes import METAS
from ecocity.interface.sessao import HUMANO, Sessao

CAIXA = pygame.Rect(0, 0, 680, 650)
CAIXA.center = (LARGURA // 2, ALTURA // 2)

JOGAR = "jogar"
RECOMECAR = "recomecar"
REVER = "rever"
INICIO = "inicio"
ACEITAR, RECUSAR, COMECAR = "aceitar", "recusar", "comecar"
CONTINUAR, OPCOES, SAIR, SEGUINTE = "continuar", "opcoes", "sair", "seguinte"


def _botao(centro_x: int, largura: int = 180) -> pygame.Rect:
    rect = pygame.Rect(0, 0, largura, 46)
    rect.midbottom = (centro_x, CAIXA.bottom - 24)
    return rect


BOTOES_AJUDA = {JOGAR: _botao(CAIXA.centerx)}
BOTOES_FIM, BOTOES_FIM_PASSOU = (
    {
        nome: _botao(CAIXA.centerx + 196 * (i - 1))
        for i, nome in enumerate((primeiro, REVER, INICIO))
    }
    for primeiro in (RECOMECAR, SEGUINTE)
)
BOTOES_PAUSA = {
    nome: pygame.Rect(CAIXA.centerx - 150, CAIXA.y + 110 + 76 * i, 300, 54)
    for i, nome in enumerate((CONTINUAR, RECOMECAR, OPCOES, INICIO, SAIR))
}
BOTOES_CONSENTIMENTO = {
    nome: _botao(CAIXA.centerx + 98 * lado) for nome, lado in ((ACEITAR, -1), (RECUSAR, 1))
}
BOTOES_CARTA = {COMECAR: _botao(CAIXA.centerx)}
BOTOES_NIVEL = {COMECAR: _botao(CAIXA.centerx)}
prender(CAIXA, "meio")
for _botoes in (
    *(BOTOES_AJUDA, BOTOES_FIM, BOTOES_FIM_PASSOU, BOTOES_PAUSA),
    *(BOTOES_CONSENTIMENTO, BOTOES_CARTA, BOTOES_NIVEL),
):
    prender_todas(_botoes, "meio")
ROTULOS = {
    JOGAR: "Percebi",
    RECOMECAR: "Outra partida",
    REVER: "Rever decisões",
    INICIO: "Início",
    ACEITAR: "Aceito",
    RECUSAR: "Não, obrigado",
    COMECAR: "Começar",
    CONTINUAR: "Continuar",
    SEGUINTE: "Nível seguinte",
    SAIR: "Sair do jogo",
}


def botao_em(botoes: dict[str, pygame.Rect], posicao) -> str | None:
    return next((nome for nome, rect in botoes.items() if rect.collidepoint(posicao)), None)


def botoes_do_fim(sessao: Sessao) -> dict[str, pygame.Rect]:
    """Depois de passar um nível, o primeiro botão leva ao seguinte."""
    return BOTOES_FIM_PASSOU if sessao.nivel_seguinte else BOTOES_FIM


def _caixa(
    ecra: pygame.Surface, titulo: str, botoes: dict[str, pygame.Rect], rato, rotulos=ROTULOS
) -> None:
    desenhar_caixa(ecra, titulo)
    for i, (nome, rect) in enumerate(botoes.items()):
        principal = i == 0
        letra = tema.botao(ecra, rect, rect.collidepoint(rato), principal, 10)
        tema.escrever(ecra, rotulos[nome], rect.center, 18, letra, True, "center")


def desenhar_caixa(ecra: pygame.Surface, titulo: str) -> None:
    """Escurece o jogo e põe a janela no meio, só com o título."""
    veu = pygame.Surface(ecra.get_size(), pygame.SRCALPHA)
    veu.fill((6, 12, 24, 176))
    ecra.blit(veu, (0, 0))
    tema.janela(ecra, CAIXA)
    posicao = (CAIXA.centerx, CAIXA.y + 24)
    tema.escrever(ecra, titulo, posicao, 30, tema.DESTAQUE, True, "midtop")


def ajuda(ecra: pygame.Surface, sessao: Sessao, rato) -> None:
    _caixa(ecra, "Constrói uma cidade equilibrada", BOTOES_AJUDA, rato)
    turnos = sessao.regras.turnos
    falencia = sessao.regras["economia"]["turnos_falencia"]
    y = CAIXA.y + 78
    textos = (
        (
            "Em cada turno",
            "Escolhe um edifício em baixo e clica numa casa em destaque. Também podes poupar.",
        ),
        (
            "Para crescer sem gastar terreno",
            "Escolhe Melhorar e clica num edifício teu. Cada um melhora uma vez: uma habitação "
            "passa a Prédio, e uma indústria quase deixa de poluir.",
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
            f"Se não souberes o que fazer, pergunta {actual().a_quem} (F4).",
        ),
        (
            "Para ver a cidade",
            "Arrasta o mapa ou usa W A S D. A roda do rato aproxima. "
            "C: a tua cidade. R: a do rival. T: as duas. "
            "M: mapas de calor. Tab: painéis. F11: ecrã inteiro.",
        ),
    )
    _paragrafos(ecra, textos, y)


def _paragrafos(ecra: pygame.Surface, textos: tuple[tuple[str, str], ...], y: int) -> None:
    for titulo, texto in textos:
        tema.escrever(ecra, titulo, (CAIXA.x + 36, y), 17, negrito=True)
        for linha in tema.partir(texto, CAIXA.w - 72, 16):
            y += 21
            tema.escrever(ecra, linha, (CAIXA.x + 36, y), 16, tema.TEXTO_FRACO)
        y += 31


def pausa(ecra: pygame.Surface, rato) -> None:
    rotulos = ROTULOS | {
        RECOMECAR: "Recomeçar",
        OPCOES: "Opções",
        INICIO: "Ir para o início",
    }
    _caixa(ecra, "Pausa", BOTOES_PAUSA, rato, rotulos)


def nivel(ecra: pygame.Surface, sessao: Sessao, rato) -> None:
    """O que o nível ensina e o que é preciso para o passar, antes de começar."""
    este = sessao.nivel
    _caixa(ecra, este.nome, BOTOES_NIVEL, rato)
    textos = [("Vais aprender", f"{este.ensina}."), ("O que se passa", este.descricao)]
    if este.mundos:
        textos[1] = ("A tua cidade", este.mundos[sessao.estilo_do_mundo]["frase"])
    prazo = f"Tens {este.turnos} turnos."
    textos.append(("O objectivo", f"{pedido(este)} {prazo}"))
    _paragrafos(ecra, tuple(textos), CAIXA.y + 92)


def espera(ecra: pygame.Surface) -> None:
    """Enquanto se cria o mundo do nível 5: demora um ou dois segundos."""
    caixa = pygame.Rect(0, 0, 420, 90)
    caixa.center = CAIXA.center
    tema.janela(ecra, caixa)
    tinta.rect(ecra, tema.DESTAQUE, caixa, 2, border_radius=14)
    tema.escrever(ecra, "A preparar a tua cidade…", caixa.center, 20, negrito=True, ancora="center")


def consentimento(ecra: pygame.Surface, rato) -> None:
    """Antes de gravar qualquer coisa, diz o que se guarda e o que não se guarda."""
    _caixa(ecra, "Queres ajudar o estudo?", BOTOES_CONSENTIMENTO, rato)
    textos = (
        (
            "O que te pedimos",
            "Uma partida normal, mas a jogar como diz uma carta que te sai em sorte. "
            "Serve para saber se a IA reconhece o estilo de pessoas verdadeiras.",
        ),
        (
            "O que se guarda",
            "A carta, as jogadas da partida e 21 números que as resumem. "
            "Fica tudo neste computador, na pasta partidas.",
        ),
        (
            "O que não se guarda",
            "O teu nome, a data ou outra coisa que diga quem és. "
            "Se saíres a meio, não se guarda nada.",
        ),
    )
    _paragrafos(ecra, textos, CAIXA.y + 84)


def carta(ecra: pygame.Surface, sessao: Sessao, rato) -> None:
    _caixa(ecra, "A tua carta secreta", BOTOES_CARTA, rato)
    estilo = sessao.regras["estilos"][sessao.estudo.carta]
    y = CAIXA.y + 100
    tema.escrever(ecra, estilo["nome"], (CAIXA.centerx, y), 34, negrito=True, ancora="midtop")
    y += 62
    fim = "Joga assim até ao fim. Se te esqueceres, carrega em F5."
    for texto, cor in ((estilo["carta"], tema.TEXTO), (fim, tema.TEXTO_FRACO)):
        for linha in tema.partir(texto, CAIXA.w - 120, 19):
            tema.escrever(ecra, linha, (CAIXA.centerx, y), 19, cor, ancora="midtop")
            y += 27
        y += 18


def _missoes(ecra: pygame.Surface, sessao: Sessao, y: int) -> None:
    if sessao.estudo:
        texto = "Obrigado! A partida ficou guardada para o estudo."
        if not sessao.estudo.guardada:
            texto = "Não foi possível guardar a partida para o estudo."
        tema.escrever(ecra, texto, (CAIXA.centerx, y), 16, tema.DESTAQUE, ancora="midtop")
        return
    segue = sessao.acompanhamento
    if not segue or not segue.acabadas:
        return
    texto = f"Missões cumpridas: {segue.estrelas} de {len(segue.acabadas)}"
    tema.escrever(ecra, texto, (CAIXA.centerx, y), 15, tema.TEXTO_FRACO, ancora="midtop")


def _objectivo(ecra: pygame.Surface, sessao: Sessao, licao: str) -> None:
    """O que se pedia, até onde se chegou, e o que o nível queria ensinar."""
    textos = [f"{METAS[m.area]} {m.valor:.0f} (mínimo {m.minimo})" for m in sessao.objectivo]
    larguras = [tema.medir(t, 15, True) + 24 for t in textos]
    x, y = CAIXA.centerx - (sum(larguras) + 14 * (len(textos) - 1)) // 2, CAIXA.y + 232
    for meta, texto, largura in zip(sessao.objectivo, textos, larguras, strict=True):
        tema.visto(ecra, (x + 8, y), meta.cumprida)
        tema.escrever(ecra, texto, (x + 22, y), 15, tema.TEXTO, True, "midleft")
        x += largura + 14
    y += 16
    for linha in tema.partir(licao, CAIXA.w - 72, 15):
        tema.escrever(ecra, linha, (CAIXA.centerx, y), 15, tema.TEXTO_FRACO, ancora="midtop")
        y += 20


MOTIVOS = ("passar", "com folga", "sem ajuda")


def _estrelas(ecra: pygame.Surface, sessao: Sessao) -> None:
    """As três do nível, com o que cada uma quer dizer."""
    for i, (ganha, motivo) in enumerate(zip(sessao.estrelas, MOTIVOS, strict=True)):
        x = CAIXA.centerx + 84 * (i - 1)
        cor = tema.DESTAQUE if ganha else tema.CONTORNO
        estrela(ecra, (x, CAIXA.y + (160 if i == 1 else 168)), 24 if i == 1 else 19, cor)
        baixo = (x, CAIXA.y + (196 if i == 1 else 190))
        tema.escrever(ecra, motivo, baixo, 12, tema.TEXTO_FRACO, ancora="midtop")


def _historia(ecra: pygame.Surface, sessao: Sessao) -> None:
    """O gráfico e a jogada que mais fez subir a cidade."""
    melhor = balanco.a_que_mais_pesou(sessao.efeitos, HUMANO)
    marca = (melhor.turno, HUMANO) if melhor else None
    rect = pygame.Rect(CAIXA.x + 32, CAIXA.y + 306, CAIXA.w - 64, 200)
    grafico.desenhar(ecra, rect, sessao.historia, sessao.nomes.curtos, marca)
    if melhor:
        dona = "A jogada que mais pesou" if not sessao.demo else "O que mais pesou na cidade 1"
        texto = f"{dona}: {melhor.texto}, no turno {melhor.turno} (+{tema.numero(melhor.ids)})"
        meio = (CAIXA.centerx, CAIXA.y + 512)
        for linha in tema.partir(texto, CAIXA.w - 60, 15)[:2]:
            rect = tema.escrever(ecra, linha, meio, 15, tema.DESTAQUE, ancora="midtop")
            meio = (CAIXA.centerx, rect.bottom + 1)


CORES_DA_FESTA = ((255, 214, 92), (104, 168, 240), (240, 140, 50), (134, 214, 160), (238, 90, 90))


def confetes(ecra: pygame.Surface, relogio: float) -> None:
    """Papéis a cair. O sítio de cada um sai do número dele e do tempo: não há nada a guardar."""
    largura, altura = ecra.get_size()
    lado, janela = tinta.px(8), tinta.caixa(CAIXA)
    for i in range(150):
        queda = (relogio * (0.05 + 0.0006 * (i * 37 % 100)) / 1000 * 4 + i * 0.618) % 1
        x = (i * 0.7548 % 1) * largura + tinta.px(26) * sin(relogio / 500 + i)
        volta = abs(sin(relogio / 240 + i * 1.7))
        papel = pygame.Rect(0, 0, lado, max(2, round(lado * 0.7 * volta)))
        papel.center = (round(x), round(queda * (altura + 40)) - 20)
        if not janela.colliderect(papel):  # o texto tem de se ler
            pygame.draw.rect(ecra, CORES_DA_FESTA[i % 5], papel)


def fim(ecra: pygame.Surface, sessao: Sessao, rato) -> None:
    desfecho = sessao.desfecho()
    _caixa(ecra, desfecho.titulo, botoes_do_fim(sessao), rato)
    y = CAIXA.y + 66
    for linha in tema.partir(desfecho.explicacao, CAIXA.w - 72, 16):
        tema.escrever(ecra, linha, (CAIXA.centerx, y), 16, ancora="midtop")
        y += 21
    for jogador, nome in enumerate(sessao.nomes.titulos):
        x = CAIXA.centerx + (216 if jogador else -216)
        cor = tema.JOGADORES[jogador]
        tema.escrever(ecra, nome, (x, CAIXA.y + 116), 18, cor, True, "midtop")
        ids = tema.numero(sessao.resumos[jogador].ids)
        tema.escrever(ecra, ids, (x, CAIXA.y + 138), 48, negrito=True, ancora="midtop")
        if not sessao.nivel:
            saldo = tema.moedas(sessao.estado.cidades[jogador].saldo)
            tema.escrever(ecra, saldo, (x, CAIXA.y + 200), 15, tema.TEXTO_FRACO, ancora="midtop")
    _historia(ecra, sessao)
    _missoes(ecra, sessao, CAIXA.y + 552)
    if sessao.nivel:
        _estrelas(ecra, sessao)
        _objectivo(ecra, sessao, desfecho.licao)
        return
    rio = f"Turno {sessao.estado.turno} · rio a {tema.numero(sessao.estado.rio)}"
    if sessao.demo:
        rio += f" · semente {sessao.semente}"
    tema.escrever(ecra, rio, (CAIXA.centerx, CAIXA.y + 246), 16, tema.TEXTO_FRACO, ancora="midtop")
