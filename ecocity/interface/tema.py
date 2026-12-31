"""Cores, letras e texto partilhados por todos os desenhos."""

from functools import cache, lru_cache

import pygame

from ecocity.interface import tinta

FUNDO = (18, 38, 43)
PAINEL = (27, 53, 59)
PAINEL_CLARO = (38, 71, 78)
CONTORNO = (64, 104, 110)
VIDRO = (20, 42, 47, 232)  # os painéis deixam ver um pouco da cidade
VIDRO_CLARO = (44, 84, 92, 240)
BORDA = (120, 170, 172, 90)
TEXTO = (238, 243, 236)
TEXTO_FRACO = (166, 190, 188)
DESTAQUE = (255, 214, 92)
RECUSA = (255, 138, 120)

# Azul e laranja distinguem-se mesmo por quem confunde vermelho e verde.
JOGADORES = ((104, 168, 240), (240, 140, 50))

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

LETRAS = "trebuchetms,verdana,arial"


@cache
def letra(tamanho: int, negrito: bool = False) -> pygame.font.Font:
    return pygame.font.SysFont(LETRAS, tamanho, bold=negrito)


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
    imagem = _imagem(texto, tinta.px(tamanho), cor, negrito)
    real, parte = tinta.blit(ecra, imagem, **{ancora: posicao}), tinta.escala()
    return pygame.Rect(*(round(v / parte) for v in real))


def medir(texto: str, tamanho: int, negrito: bool = False) -> int:
    """Largura lógica de uma linha."""
    return round(letra(tinta.px(tamanho), negrito).size(texto)[0] / tinta.escala())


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
    tinta.vidro(ecra, VIDRO, rect, 12, BORDA)
    escrever(ecra, titulo, (rect.x + 14, rect.y + 9), 16, negrito=True)
