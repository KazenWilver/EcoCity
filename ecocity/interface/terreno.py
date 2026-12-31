"""O chão: distritos, margens, rio, ruas e a paisagem à volta, que não acaba.

Pinta-se em quadrados grandes que ficam guardados. Em cada imagem só se colam os que estão à
vista, por isso deslizar pelo mapa não custa quase nada.
"""

from functools import lru_cache

import pygame

from ecocity.interface import sprites, tema
from ecocity.interface.camara import Camara
from ecocity.nucleo.estado import Estado
from ecocity.nucleo.mapa import Casa, Mapa, Zona

QUADRADO = 512  # pontos
MAX_QUADRADOS = 160
POR_IMAGEM = 2  # quadrados velhos que se refazem de cada vez, para não haver solavancos
FUNDURA = 0.10  # altura da margem, em relação ao lado

RELVA = ((150, 190, 98), (143, 184, 93))
RELVA_2 = ((166, 190, 98), (160, 185, 93))
SECA, SECA_FORA = (206, 186, 112), (186, 164, 96)
AREIA = ((226, 205, 150), (221, 199, 143))
BARRANCO = (168, 134, 92)
MATO, SAVANA, TERRA = (104, 148, 74), (164, 168, 88), (188, 146, 96)
LAVRA = (150, 108, 72)
GRELHA = 0.07  # quanto escurece a linha entre as casas

ALTAS_NO_MATO = ("arvore_1", "arvore_2", "arvore_3", "arvore_4", "palmeira_1")
ALTAS_NA_SAVANA = ("acacia", "acacia", "imbondeiro", "arvore_2")
BAIXAS = ("erva_1", "erva_2", "arbusto_1", "arbusto_2", "pedra_1", "flor_1", "flor_2")
NA_MARGEM = ("palmeira_1", "palmeira_2", "palmeira_3", "mangue", "mangue")


def acaso(x: int, y: int, sal: int) -> float:
    """Um número entre 0 e 1 que só depende da casa: a paisagem é sempre a mesma."""
    n = (x * 374761393 + y * 668265263 + sal * 982451653) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65536


def _ondas(x: int, y: int, sal: int, passo: int) -> float:
    """Acaso que muda devagar, para fazer manchas de mato e de savana."""
    (i, rx), (j, ry) = divmod(x, passo), divmod(y, passo)
    u, v = rx / passo, ry / passo
    cima = acaso(i, j, sal) * (1 - u) + acaso(i + 1, j, sal) * u
    baixo = acaso(i, j + 1, sal) * (1 - u) + acaso(i + 1, j + 1, sal) * u
    return cima * (1 - v) + baixo * v


def mascara(casa: Casa, ruas: frozenset[Casa]) -> int:
    """Os lados por onde a rua continua: 1 e 2 na coluna, 4 e 8 na linha."""
    x, y = casa
    lados = ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1))
    return sum(1 << i for i, lado in enumerate(lados) if lado in ruas)


class Terreno:
    def __init__(self, mapa: Mapa):
        self.mapa = mapa
        # Cada quadrado guarda a versão da cidade, a parte dela que lhe toca e a imagem.
        self._quadrados: dict[tuple, tuple[tuple, tuple, pygame.Surface]] = {}
        # A paisagem é sempre a mesma: cada casa só se calcula uma vez.
        self._paisagem = lru_cache(maxsize=60_000)(self._ver_paisagem)

    def _versao(self, estado: Estado) -> tuple:
        """O que muda o chão. Se for igual, o que está pintado ainda serve."""
        seca = any(e.tipo == "seca" and e.activo(estado.turno) for e in estado.eventos)
        donos = frozenset((c, e.dono) for c, e in estado.edificios.items())
        return estado.estradas, donos, round(estado.rio / 5), seca

    def desenhar(self, ecra: pygame.Surface, camara: Camara, estado: Estado) -> None:
        versao, (ox, oy) = self._versao(estado), camara.origem
        largura, altura = ecra.get_size()
        por_refazer = POR_IMAGEM
        for i in range(-ox // QUADRADO, (largura - ox) // QUADRADO + 1):
            for j in range(-oy // QUADRADO, (altura - oy) // QUADRADO + 1):
                chave = (camara.lado, i, j)
                feito = self._quadrados.pop(chave, None)
                if feito is None or feito[0] != versao:
                    casas = self._casas(*chave)
                    parte = self._parte(casas, versao)
                    if feito and feito[1] == parte:
                        feito = (versao, parte, feito[2])  # mudou noutro sítio da cidade
                    elif feito is None or por_refazer > 0:
                        por_refazer -= feito is not None
                        feito = (versao, parte, self._pintar(camara.lado, casas, estado, versao))
                self._quadrados[chave] = feito  # volta ao fim da fila: foi usado agora
                ecra.blit(feito[2], (ox + i * QUADRADO, oy + j * QUADRADO))
        while len(self._quadrados) > MAX_QUADRADOS:
            del self._quadrados[next(iter(self._quadrados))]

    @staticmethod
    def _casas(lado: int, i: int, j: int) -> list[tuple[int, int, int, int]]:
        """As casas que tocam num quadrado e o ponto onde fica o canto de cima de cada uma."""
        meio, quarto = lado // 2, lado // 4
        x0, y0 = i * QUADRADO, j * QUADRADO
        # Uma árvore mais abaixo pode tapar um pouco deste quadrado: contam mais filas.
        filas = range(y0 // quarto - 2, (y0 + QUADRADO) // quarto + 6)
        lados = range(x0 // meio - 2, (x0 + QUADRADO) // meio + 3)
        return [
            ((s + d) // 2, (s - d) // 2, d * meio - x0, s * quarto - y0)
            for s in filas
            for d in lados
            if (s + d) % 2 == 0
        ]

    def _parte(self, casas: list[tuple[int, int, int, int]], versao: tuple) -> tuple:
        """O que, na cidade, muda este quadrado. O desenho de uma rua depende das vizinhas."""
        estradas, donos, rio, seca = versao
        minhas = {(x, y) for x, y, _, _ in casas}
        ruas = frozenset((c, mascara(c, estradas)) for c in estradas & minhas)
        molhado = any(self._zona(x, y) is Zona.RIO for x, y in minhas)
        return ruas, frozenset(d for d in donos if d[0] in minhas), rio if molhado else None, seca

    def _pintar(self, lado: int, casas: list, estado: Estado, versao: tuple) -> pygame.Surface:
        tela = pygame.Surface((QUADRADO, QUADRADO))
        quarto = lado // 4
        agua = [c for c in casas if self._zona(c[0], c[1]) is Zona.RIO]
        for x, y, px, py in agua:
            self._agua(tela, x, y, px, py + round(lado * FUNDURA), lado, estado.rio)
        for x, y, px, py in casas:
            if self._zona(x, y) is not Zona.RIO:
                self._chao(tela, x, y, px, py, lado, versao)
        for x, y, px, py in casas:
            meio_da_casa = (px, py + quarto)
            if (x, y) in estado.estradas:
                if self._zona(x, y) is not Zona.RIO:
                    nome = f"ruas/{mascara((x, y), estado.estradas)}"
                    sprites.colar(tela, sprites.imagem(nome, lado), meio_da_casa)
            elif (x, y) in estado.edificios:
                cor = tema.JOGADORES[estado.edificios[x, y].dono]
                pygame.draw.polygon(tela, cor, self._losango(px, py, lado))
            elif planta := self._paisagem(x, y, versao[-1])[1]:
                sprites.colar(tela, sprites.imagem(f"natureza/{planta}", lado), meio_da_casa)
        return tela

    def _ver_paisagem(self, x: int, y: int, seca: bool) -> tuple[tuple, str | None]:
        return self._cor(x, y, seca), self._planta(x, y)

    def _zona(self, x: int, y: int) -> Zona:
        return self.mapa.zona((x, y))

    @staticmethod
    def _losango(px: int, py: int, lado: int) -> list[tuple[int, int]]:
        meio, quarto = lado // 2, lado // 4
        return [(px, py), (px + meio, py + quarto), (px, py + 2 * quarto), (px - meio, py + quarto)]

    def _agua(self, tela, x: int, y: int, px: int, py: int, lado: int, rio: float) -> None:
        cor = tema.misturar(tema.RIO_MORTO, tema.RIO_LIMPO, rio / 100)
        da_borda = min(x, self.mapa.colunas - 1 - x) - self.mapa.colunas_distrito
        fundo = 0.10 * (da_borda - self.mapa.colunas_margem)  # mais escuro no meio
        cor = tema.misturar(cor, (14, 60, 96), fundo + 0.05 * acaso(x, y, 1))
        pygame.draw.polygon(tela, cor, self._losango(px, py, lado))

    def _chao(self, tela, x: int, y: int, px: int, py: int, lado: int, versao: tuple) -> None:
        cor, dentro = self._paisagem(x, y, versao[-1])[0], self.mapa.contem((x, y))
        pontos = self._losango(px, py, lado)
        if self._zona(x + 1, y) is Zona.RIO:  # a parede da margem, virada para nós
            baixo = round(lado * FUNDURA)
            (_, _), (dx, dy), (bx, by), _ = pontos
            parede = [(dx, dy), (bx, by), (bx, by + baixo), (dx, dy + baixo)]
            pygame.draw.polygon(tela, BARRANCO, parede)
        pygame.draw.polygon(tela, cor, pontos)
        if dentro:
            pygame.draw.polygon(tela, tema.misturar(cor, (60, 80, 30), GRELHA * 2), pontos, 1)

    def _cor(self, x: int, y: int, seca: bool) -> tuple:
        zona, par = self._zona(x, y), (x + y) % 2
        if zona is Zona.MARGEM:
            return AREIA[par]
        if self.mapa.contem((x, y)):
            relva = RELVA if zona is Zona.DISTRITO_1 else RELVA_2
            return tema.misturar(relva[par], SECA, 0.7 if seca else 0)
        if self._lavra(x, y):
            return LAVRA
        verde = _ondas(x, y, 2, 7)
        cor = tema.misturar(SAVANA, MATO, min(1, max(0, 2.6 * verde - 0.8)))
        cor = tema.misturar(cor, TERRA, 0.5 * max(0, _ondas(x, y, 3, 4) - 0.6) / 0.4)
        cor = tema.misturar(cor, (90, 110, 50), 0.10 * acaso(x, y, 4))
        return tema.misturar(cor, SECA_FORA, 0.6 if seca else 0)

    def _longe(self, x: int, y: int) -> int:
        """Casas até à borda do mapa. Zero lá dentro."""
        return max(-x, x - self.mapa.colunas + 1, -y, y - self.mapa.linhas + 1, 0)

    def _lavra(self, x: int, y: int) -> bool:
        """Campos cultivados, em rectângulos, não muito longe das cidades."""
        i, j = x // 5, y // 4
        inteiro = x % 5 != 4 and y % 4 != 3
        cantos = [(5 * i, 4 * j), (5 * i + 4, 4 * j + 3)]
        fora = all(2 <= self._longe(*c) < 14 for c in cantos)
        seco = all(self._zona(*c) not in (Zona.RIO, Zona.MARGEM) for c in cantos)
        return inteiro and fora and seco and acaso(i, j, 5) < 0.3

    def _planta(self, x: int, y: int) -> str | None:
        """O que cresce numa casa vazia. Dentro do mapa só coisas baixas: nada parece um parque."""
        zona, sorte, qual = self._zona(x, y), acaso(x, y, 6), acaso(x, y, 7)
        longe = self._longe(x, y)
        if zona is Zona.RIO:
            return None
        if longe < 2:
            if zona is Zona.MARGEM or sorte > 0.16:
                return None
            return BAIXAS[int(qual * len(BAIXAS))]
        if self._lavra(x, y):
            return "milho" if acaso(x // 5, y // 4, 8) < 0.55 else "horta"
        if zona is Zona.MARGEM:
            return NA_MARGEM[int(qual * len(NA_MARGEM))] if sorte < 0.5 else None
        verde = _ondas(x, y, 2, 7)
        if verde > 0.55:
            altas = ALTAS_NO_MATO if sorte < 0.62 else None
        else:
            altas = ALTAS_NA_SAVANA if sorte < 0.10 else None
        if altas:
            return altas[int(qual * len(altas))]
        if sorte > 0.72:
            return "capim" if verde < 0.5 and qual < 0.7 else BAIXAS[int(qual * len(BAIXAS))]
        return None
