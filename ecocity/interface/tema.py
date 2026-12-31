"""Cores, letras e texto partilhados por todos os desenhos."""

from functools import cache, lru_cache

import pygame

FUNDO = (18, 38, 43)
PAINEL = (27, 53, 59)
PAINEL_CLARO = (38, 71, 78)
CONTORNO = (64, 104, 110)
TEXTO = (238, 243, 236)
TEXTO_FRACO = (166, 190, 188)
DESTAQUE = (255, 214, 92)
RECUSA = (255, 138, 120)

# Azul e laranja distinguem-se mesmo por quem confunde vermelho e verde.
JOGADORES = ((104, 168, 240), (240, 140, 50))

TERRA = ((205, 220, 178), (218, 214, 176))
AREIA = (232, 210, 156)
RIO_LIMPO = (66, 158, 200)
RIO_TEXTO = (112, 190, 226)
RIO_MORTO = (104, 88, 62)
ESTRADA = (108, 114, 120)
PONTE = (142, 104, 70)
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

# Conselhos da Kianda.
GRAUS = {
    "Urgente": RECUSA,
    "Evita": (214, 160, 255),
    "Recomenda": (134, 214, 160),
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
    imagem = _imagem(texto, tamanho, cor, negrito)
    return ecra.blit(imagem, imagem.get_rect(**{ancora: posicao}))


def partir(texto: str, largura: int, tamanho: int, negrito: bool = False) -> list[str]:
    """Divide o texto em linhas que cabem na largura."""
    linhas = [""]
    for palavra in texto.split():
        tentativa = f"{linhas[-1]} {palavra}".strip()
        if linhas[-1] and letra(tamanho, negrito).size(tentativa)[0] > largura:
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
        pygame.draw.circle(ecra, TEXTO_FRACO, centro, raio - 1, 2)
        return
    pygame.draw.circle(ecra, CUMPRIDO, centro, raio)
    pontos = [(x - raio // 2, y), (x - 1, y + raio // 2 - 1), (x + raio // 2, y - raio // 2 + 1)]
    pygame.draw.lines(ecra, FUNDO, False, pontos, 3)


def moldura(ecra: pygame.Surface, rect: pygame.Rect, titulo: str) -> None:
    pygame.draw.rect(ecra, PAINEL, rect, border_radius=10)
    escrever(ecra, titulo, (rect.x + 14, rect.y + 9), 16, negrito=True)
