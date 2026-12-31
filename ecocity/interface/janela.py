"""Abre a janela do Pygame e faz o jogo andar, imagem a imagem."""

import ctypes
import sys
from concurrent.futures import ProcessPoolExecutor

import pygame

from ecocity.aprendizagem.estudo import PASTA
from ecocity.aprendizagem.modelo import carregar_modelo
from ecocity.aprendizagem.perfil import FICHEIRO as PERFIL
from ecocity.aprendizagem.perfil import carregar_perfil
from ecocity.configuracao import carregar
from ecocity.interface.app import App
from ecocity.interface.disposicao import ALTURA, LARGURA
from ecocity.interface.montra import criar_montra
from ecocity.interface.sessao import Sessao
from ecocity.interface.som import Som
from ecocity.nucleo.regras import carregar_regras

PARTIDA = PERFIL.parent / "partida.json"


def abrir_janela(inteiro: bool) -> pygame.Surface:
    """Ecrã inteiro com os pontos todos do ecrã, ou uma janela que se pode esticar."""
    if inteiro:
        return pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
    return pygame.display.set_mode((LARGURA, ALTURA), pygame.RESIZABLE)


def main(semente: int) -> None:
    opcoes = carregar("interface")
    # Noutro processo, e não noutra linha de execução: em Python só uma corre de cada vez.
    pensador = ProcessPoolExecutor(max_workers=1)
    pensador.submit(carregar_regras)  # acorda-o já, para não se esperar na primeira jogada
    sessao = Sessao(
        carregar_regras(),
        semente,
        opcoes["atraso_rival_ms"],
        executor=pensador,
        modelo=carregar_modelo(),
        perfil=carregar_perfil(),
        pasta_do_estudo=PASTA,
        ficheiro_da_partida=PARTIDA,
    )
    if sys.platform == "win32":
        # Sem isto, o Windows amplia a janela e as imagens ficam desfocadas.
        ctypes.windll.user32.SetProcessDPIAware()
    pygame.mixer.pre_init(buffer=512)  # sem isto, o som chegava atrasado
    pygame.init()
    pygame.display.set_caption("EcoCity")
    inteiro = opcoes["ecra_inteiro"]
    ecra = abrir_janela(inteiro)
    relogio = pygame.time.Clock()
    app = App(sessao, opcoes["ms_por_custo"], Som(sessao.perfil.som))
    app.montra = criar_montra(semente, opcoes["ms_por_custo"])
    app.bordas = inteiro
    app.animar = True
    app._aplicar_opcoes()
    app.redimensionar(ecra)
    while app.correr:
        for evento in pygame.event.get():
            if evento.type == pygame.KEYDOWN and evento.key == pygame.K_F11:
                inteiro = app.bordas = not inteiro
                app.redimensionar(abrir_janela(inteiro))
            elif evento.type == pygame.VIDEORESIZE:
                app.redimensionar(pygame.display.get_surface())
            else:
                app.processar(evento)
        app.passar_tempo(relogio.tick(opcoes["imagens_por_segundo"]))
        app.desenhar(app.ecra)
        pygame.display.flip()
    pensador.shutdown(wait=False, cancel_futures=True)
    pygame.quit()
