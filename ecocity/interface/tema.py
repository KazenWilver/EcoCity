"""Cores, letras e texto partilhados por todos os desenhos."""

from functools import cache, lru_cache
from pathlib import Path

import pygame

from ecocity.interface import tinta

# Azul de noite, creme e ouro: destacam-se do verde e do azul-claro da cidade.
FUNDO = (15, 27, 46)
PAINEL = (25, 43, 69)
PAINEL_CLARO = (39, 64, 98)
CONTORNO = (78, 113, 156)
VIDRO = (19, 34, 57, 236)  # os painéis deixam ver um pouco da cidade
VIDRO_CLARO = (44, 74, 112, 244)
VIDRO_CIMA = (36, 60, 94, 240)  # a luz vem de cima: cada painel escurece até ao fundo
BORDA = (150, 186, 226, 96)
TEXTO = (250, 246, 234)
TEXTO_FRACO = (178, 197, 219)
DESTAQUE = (255, 208, 86)
DESTAQUE_FUNDO = (232, 158, 38)  # a parte de baixo do que é dourado
RECUSA = (255, 146, 128)

# As fichas do menu: o céu por trás do edifício.
CEU = ((126, 190, 224), (66, 116, 158))
CEU_APAGADO = ((62, 84, 110), (40, 58, 82))

OURO = ((255, 232, 140), (240, 170, 44), (176, 108, 20))  # luz, corpo e aro da moeda

# Azul e laranja distinguem-se mesmo por quem confunde vermelho e verde.
JOGADORES = ((96, 178, 255), (255, 152, 66))

RIO_LIMPO = (66, 158, 200)
RIO_TEXTO = (112, 190, 226)
RIO_MORTO = (104, 88, 62)
# Casas exploradas pela pesquisa: da primeira à última.
EXPLORADA = ((250, 240, 255), (128, 72, 160))
# Casas riscadas pelo CSP, por família de restrições.
RESTRICOES = {
    "poluicao": (176, 58, 46),
    "servico": (142, 84, 178),
    "agua": (0, 146, 190),
    "espaco": (52, 60, 150),
    "orcamento": (150, 108, 10),
}

# Conselhos do Willfredy.
GRAUS = {
    "Urgente": RECUSA,
    "Evita": (214, 160, 255),
    "Recomenda": (134, 214, 160),
    "Melhora": (120, 200, 240),
    "Poupa": DESTAQUE,
}

# A letra repete o que a cor diz, para quem não a distingue.
LETRAS_DAS_RESTRICOES = {
    "poluicao": "P",
    "servico": "S",
    "agua": "A",
    "espaco": "E",
    "orcamento": "D",
}
CUMPRIDO = (134, 214, 160)

PASTA_DAS_LETRAS = Path(__file__).resolve().parent / "letras"
RESERVA = "trebuchetms,verdana,arial"  # se faltarem os ficheiros da letra


_grande = False
PEQUENA = 15  # até aqui, a letra cresce quando se pede letra grande


def aumentar_letra(sim: bool) -> None:
    global _grande
    _grande = sim


def _acertar(tamanho: int) -> int:
    """Só cresce o texto pequeno, que é o que custa a ler. O grande já não cabia."""
    return tamanho + 1 if _grande and tamanho <= PEQUENA else tamanho


@cache
def letra(tamanho: int, negrito: bool = False) -> pygame.font.Font:
    ficheiro = PASTA_DAS_LETRAS / f"Fredoka-{'Bold' if negrito else 'Regular'}.ttf"
    if ficheiro.exists():
        return pygame.font.Font(str(ficheiro), tamanho)
    return pygame.font.SysFont(RESERVA, tamanho, bold=negrito)


@lru_cache(maxsize=512)
def _imagem(texto: str, tamanho: int, cor: tuple, negrito: bool) -> pygame.Surface:
    return letra(tamanho, negrito).render(texto, True, cor)


def escrever(
    ecra: pygame.Surface,
    texto: str,
    posicao: tuple[int, int],
    tamanho: int = 15,
    cor: tuple = TEXTO,
    negrito: bool = False,
    ancora: str = "topleft",
) -> pygame.Rect:
    """Escreve uma linha. ``ancora`` é o ponto do texto que fica em ``posicao``."""
    imagem = _imagem(texto, tinta.px(_acertar(tamanho)), cor, negrito)
    real, parte = tinta.blit(ecra, imagem, **{ancora: posicao}), tinta.escala()
    return pygame.Rect(*(round(v / parte) for v in real))


def medir(texto: str, tamanho: int, negrito: bool = False) -> int:
    """Largura lógica de uma linha."""
    return round(letra(tinta.px(_acertar(tamanho)), negrito).size(texto)[0] / tinta.escala())


def marcar(ecra: pygame.Surface, texto: str, ponto, altura: int, cor: tuple = TEXTO) -> None:
    """Escreve no mapa, com contorno escuro para se ler por cima de tudo.

    ``ponto`` e ``altura`` são do ecrã: o texto cresce com as casas.
    """
    x, y = ponto
    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        sombra = _imagem(texto, altura, FUNDO, True)
        ecra.blit(sombra, sombra.get_rect(center=(x + dx, y + dy)))
    imagem = _imagem(texto, altura, cor, True)
    ecra.blit(imagem, imagem.get_rect(center=(x, y)))


def partir(texto: str, largura: int, tamanho: int, negrito: bool = False) -> list[str]:
    """Divide o texto em linhas que cabem na largura."""
    linhas = [""]
    for palavra in texto.split():
        tentativa = f"{linhas[-1]} {palavra}".strip()
        if linhas[-1] and medir(tentativa, tamanho, negrito) > largura:
            linhas.append(palavra)
        else:
            linhas[-1] = tentativa
    return linhas


def misturar(a: tuple, b: tuple, parte: float) -> tuple[int, int, int]:
    """Cor entre ``a`` (parte 0) e ``b`` (parte 1)."""
    return tuple(round(x + (y - x) * parte) for x, y in zip(a, b, strict=True))


def numero(valor: float) -> str:
    """Uma casa decimal, com vírgula."""
    return f"{valor:.1f}".replace(".", ",")


def moedas(valor: int) -> str:
    return f"{valor} moedas".replace("-", "−")


def com_sinal(valor: float) -> str:
    texto = f"{valor:+.1f}" if isinstance(valor, float) else f"{valor:+}"
    return texto.replace("-", "−").replace(".", ",")


def visto(ecra: pygame.Surface, centro: tuple[int, int], cumprido: bool, raio: int = 8) -> None:
    """Um visto se está cumprido, um círculo vazio se não. Não depende da cor."""
    x, y = centro
    if not cumprido:
        tinta.circle(ecra, TEXTO_FRACO, centro, raio - 1, 2)
        return
    tinta.circle(ecra, CUMPRIDO, centro, raio)
    pontos = [(x - raio // 2, y), (x - 1, y + raio // 2 - 1), (x + raio // 2, y - raio // 2 + 1)]
    tinta.lines(ecra, FUNDO, False, pontos, 3)


def moldura(ecra: pygame.Surface, rect: pygame.Rect, titulo: str) -> None:
    painel(ecra, rect)
    escrever(ecra, titulo, (rect.x + 14, rect.y + 8), 17, negrito=True)


def painel(ecra: pygame.Surface, rect, raio: int = 14) -> None:
    """O fundo de tudo o que fica por cima da cidade."""
    tinta.degrade(ecra, VIDRO_CIMA, VIDRO, rect, raio, BORDA)


def janela(ecra: pygame.Surface, rect) -> None:
    """Uma janela no meio do ecrã: não deixa ver o que está por trás."""
    tinta.degrade(ecra, (*PAINEL_CLARO, 255), (*PAINEL, 255), rect, 18, BORDA)


def botao(
    ecra: pygame.Surface,
    rect,
    sobre: bool = False,
    principal: bool = False,
    raio: int = 8,
) -> tuple:
    """Um botão com volume. Devolve a cor com que se escreve nele."""
    cima, baixo = (DESTAQUE, DESTAQUE_FUNDO) if principal else (CONTORNO, PAINEL_CLARO)
    if principal:
        cima = misturar(cima, (255, 255, 255), 0.35)
    if sobre:
        cima, baixo = (misturar(c, (255, 255, 255), 0.18) for c in (cima, baixo))
    if not principal:
        cima = misturar(baixo, cima, 0.45)
    tinta.degrade(ecra, (*cima, 255), (*baixo, 255), rect, raio, (255, 255, 255, 60))
    return FUNDO if principal else TEXTO


def seta(ecra: pygame.Surface, rect: pygame.Rect, sentido: int, rato) -> None:
    """O botão de rodar uma escolha para a esquerda (-1) ou para a direita (1)."""
    botao(ecra, rect, rect.collidepoint(rato))
    x, y = rect.center
    pontos = [(x + 6 * sentido, y), (x - 5 * sentido, y - 7), (x - 5 * sentido, y + 7)]
    tinta.polygon(ecra, TEXTO, pontos)


def barra(
    ecra: pygame.Surface,
    rect: pygame.Rect,
    valor: float,
    cor: tuple,
    antes: float | None = None,
) -> None:
    """De 0 a 100. ``antes`` é onde a barra ainda vai: o que falta vê-se a claro ou a vermelho."""
    raio = rect.h // 2
    tinta.degrade(ecra, (8, 15, 28, 255), (30, 48, 74, 255), rect, raio, (255, 255, 255, 26))
    mostrado = valor if antes is None else antes
    if antes is not None and abs(valor - antes) > 0.5:
        maior = max(valor, antes)
        sombra = misturar(cor, (255, 255, 255), 0.55) if valor > antes else RECUSA
        _encher(ecra, rect, maior, sombra)
        mostrado = min(valor, antes)
    _encher(ecra, rect, mostrado, cor)


def _encher(ecra: pygame.Surface, rect: pygame.Rect, valor: float, cor: tuple) -> None:
    if valor <= 0:
        return
    cheio = pygame.Rect(rect.x, rect.y, max(rect.h, round(rect.w * min(100, valor) / 100)), rect.h)
    luz, sombra = misturar(cor, (255, 255, 255), 0.32), misturar(cor, FUNDO, 0.22)
    tinta.degrade(ecra, (*luz, 255), (*sombra, 255), cheio, rect.h // 2, None)


@lru_cache(maxsize=16)
def _moeda(raio: int) -> pygame.Surface:
    """Desenhada em grande e reduzida, para o contorno ficar liso."""
    luz, corpo, aro = OURO
    grande, r = pygame.Surface((raio * 8, raio * 8), pygame.SRCALPHA), raio * 4
    pygame.draw.circle(grande, aro, (r, r), r)
    pygame.draw.circle(grande, corpo, (r, round(r * 0.96)), round(r * 0.88))
    pygame.draw.circle(grande, luz, (r, round(r * 0.96)), round(r * 0.88), max(2, r // 9))
    pygame.draw.circle(grande, misturar(corpo, luz, 0.4), (r, round(r * 0.96)), round(r * 0.62))
    # Uma folha a meio: é o dinheiro de uma cidade verde.
    folha = [(0, -0.42), (0.3, -0.12), (0.26, 0.2), (0, 0.4), (-0.26, 0.2), (-0.3, -0.12)]
    pontos = [(r + x * r, r * 0.96 + y * r) for x, y in folha]
    pygame.draw.polygon(grande, aro, pontos)
    pygame.draw.line(grande, luz, (r, r * 0.7), (r, r * 1.3), max(2, r // 12))
    return pygame.transform.smoothscale(grande, (raio * 2, raio * 2))


def moeda(ecra: pygame.Surface, centro: tuple[int, int], raio: int = 8) -> None:
    tinta.blit(ecra, _moeda(max(4, tinta.px(raio))), center=centro)


def preco(ecra: pygame.Surface, texto: str, centro, cor: tuple = DESTAQUE, tamanho=15) -> None:
    """Uma moeda e o número, centrados no ponto."""
    largura = medir(texto, tamanho, True) + 19
    x = centro[0] - largura // 2
    moeda(ecra, (x + 7, centro[1]), 7)
    escrever(ecra, texto, (x + 19, centro[1]), tamanho, cor, True, "midleft")
