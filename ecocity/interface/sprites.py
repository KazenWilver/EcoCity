"""As imagens do jogo, no tamanho em que se pedem. A origem está em CREDITOS.md.

Guardam-se com a cor já multiplicada pela opacidade: reduzem-se sem ficar com bordas escuras e
colam-se mais depressa. Por isso só ``colar`` as sabe pôr no ecrã.
"""

import json
from functools import cache, lru_cache
from pathlib import Path

import pygame

PASTA = Path(__file__).resolve().parent / "sprites"
MESTRE = 192  # largura do losango nas imagens guardadas
PASSOS = 8  # imagens de cada passada
VARIANTES = {"habitacao": 4, "comercio": 2, "industria": 2, "parque": 2}
MELHORADAS = {"habitacao": 2, "comercio": 2}  # variantes dos melhorados
FIGURAS = {"estudante": 3, "trabalhador": 3, "idoso": 2, "familia": 3}

Imagem = tuple[pygame.Surface, tuple[int, int]]  # e o ponto dela que assenta no chão


@cache
def indice() -> dict[str, list[float]]:
    return json.loads((PASTA / "indice.json").read_text(encoding="utf-8"))


@cache
def _original(nome: str) -> pygame.Surface:
    imagem = pygame.image.load(str(PASTA / f"{nome}.png"))
    if nome.startswith("luzes/"):
        return imagem  # sem transparência: só se soma ao que já lá está
    if pygame.display.get_init() and pygame.display.get_surface():
        imagem = imagem.convert_alpha()
    return imagem.premul_alpha()


def _pintar(imagem: pygame.Surface, alfa: int, tom: tuple | None) -> pygame.Surface:
    if tom:
        imagem.fill((*tom, 255), special_flags=pygame.BLEND_RGBA_MULT)
    if alfa < 255:
        imagem.fill((alfa,) * 4, special_flags=pygame.BLEND_RGBA_MULT)
    return imagem


@lru_cache(maxsize=1024)
def imagem(nome: str, lado: int, alfa: int = 255, tom: tuple | None = None) -> Imagem:
    """A imagem para casas com ``lado`` pontos. ``tom`` escurece ou muda a cor."""
    original, (ax, ay) = _original(nome), indice()[nome]
    parte = lado / MESTRE
    tamanho = [max(1, round(v * parte)) for v in original.get_size()]
    pronta = pygame.transform.smoothscale(original, tamanho)
    return _pintar(pronta, alfa, tom), (round(ax * parte), round(ay * parte))


@lru_cache(maxsize=2048)
def pose(nome: str, direccao: int, passo: int, lado: int) -> Imagem:
    """Uma figura da folha: ``direccao`` é a linha e ``passo`` a coluna."""
    ax, ay, largura, altura = indice()[nome]
    parte = lado / MESTRE
    recorte = _original(nome).subsurface((passo * largura, direccao * altura, largura, altura))
    tamanho = max(1, round(largura * parte)), max(1, round(altura * parte))
    return pygame.transform.smoothscale(recorte, tamanho), (round(ax * parte), round(ay * parte))


def _por_a_luz(pronta: Imagem, cor: tuple) -> Imagem:
    figura, ancora = pronta
    figura = figura.copy()
    figura.fill((*cor, 255), special_flags=pygame.BLEND_RGBA_MULT)
    return figura, ancora


@lru_cache(maxsize=2048)
def a_luz(
    nome: str, lado: int, cor: tuple, acesas: int = 0, tom: tuple | None = None, alfa: int = 255
) -> Imagem:
    """A imagem com a cor da hora do dia. ``acesas``, de 0 a 4: quanto brilham as janelas."""
    pronta = imagem(nome, lado, alfa, tom)
    luzes = nome.replace("edificios/", "luzes/")
    if cor == (255, 255, 255) and not acesas:
        return pronta
    figura, (ax, ay) = _por_a_luz(pronta, cor)
    if acesas and luzes != nome and luzes in indice():
        brilho, (bx, by) = imagem(luzes, lado, 63 * acesas)
        figura.blit(brilho, (ax - bx, ay - by), special_flags=pygame.BLEND_RGB_ADD)
    return figura, (ax, ay)


@lru_cache(maxsize=2048)
def pose_a_luz(nome: str, direccao: int, passo: int, lado: int, cor: tuple) -> Imagem:
    pronta = pose(nome, direccao, passo, lado)
    return pronta if cor == (255, 255, 255) else _por_a_luz(pronta, cor)


def colar(ecra: pygame.Surface, pronta: Imagem, ponto: tuple[int, int]) -> None:
    """Assenta a imagem no ``ponto``, que é o meio da casa no chão."""
    figura, (ax, ay) = pronta
    lugar = (ponto[0] - ax, ponto[1] - ay)
    ecra.blit(figura, lugar, special_flags=pygame.BLEND_PREMULTIPLIED)


def do_edificio(
    tipo: str,
    casa: tuple[int, int],
    rua_em_baixo: bool,
    margem: bool = False,
    melhorado: bool = False,
) -> str:
    """O nome da imagem. A casa decide a variante; a rua, para que lado fica a porta."""
    if tipo == "parque" and margem:
        tipo, variante = "mangal", 1
    else:
        variante = 1 + (casa[0] * 7 + casa[1] * 5) % (MELHORADAS if melhorado else VARIANTES).get(
            tipo, 1
        )
    return f"edificios/{tipo}_{variante}{'m' * melhorado}_{0 if rua_em_baixo else 90}"


def da_pessoa(perfil: str, numero: int) -> str:
    return f"gente/{perfil}_{1 + numero // 4 % FIGURAS[perfil]}"


@lru_cache(maxsize=256)
def icone(nome: str, lado: int, alfa: int = 255) -> pygame.Surface:
    """Para os painéis: um edifício, uma pessoa ou uma ferramenta, num quadrado."""
    if nome in FIGURAS:
        largura, altura = indice()[f"gente/{nome}_1"][2:]
        origem = _original(f"gente/{nome}_1").subsurface((0, 2 * altura, largura, altura))
    elif f"ferramentas/{nome}" in indice():
        origem = _original(f"ferramentas/{nome}")
    else:
        origem = _original(f"edificios/{nome}_1_0")
    parte = lado / max(origem.get_size())
    tamanho = [max(1, round(v * parte)) for v in origem.get_size()]
    pronta = pygame.transform.smoothscale(origem, tamanho)
    quadrado = pygame.Surface((lado, lado), pygame.SRCALPHA)
    quadrado.blit(pronta, pronta.get_rect(center=(lado // 2, lado // 2)))
    return _pintar(quadrado, alfa, None)
