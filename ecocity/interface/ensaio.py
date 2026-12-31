"""Joga sozinho, sem janela, para provar que a pasta do jogo está completa.

Escreve o que aconteceu em ``ensaio.txt``: o executável não tem consola.
"""

import os
import traceback
from concurrent.futures import ProcessPoolExecutor
from time import sleep

import pygame

from ecocity.agentes.presidentes import criar
from ecocity.aprendizagem.modelo import carregar_modelo
from ecocity.aprendizagem.perfil import PerfilDoJogador
from ecocity.configuracao import RAIZ, carregar
from ecocity.interface.app import App
from ecocity.interface.disposicao import ALTURA, LARGURA
from ecocity.interface.sessao import Sessao
from ecocity.interface.som import NOMES, Som
from ecocity.nucleo.regras import carregar_regras

FICHEIRO = RAIZ / "ensaio.txt"
ESPERA_MAXIMA = 60  # segundos, para o outro processo arrancar e decidir
NIVEIS = ("bairro_novo", "cidade_equilibrada")  # o tutorial e o que usa mais peças


def _jogar(app: App, ecra: pygame.Surface, quem: str) -> str:
    """Um agente faz de pessoa, do primeiro turno à janela final."""
    sessao = app.sessao
    pessoa = criar(quem, sessao.base, 1)
    app.inicio_aberto = False
    while not sessao.acabou:
        if sessao.vez_do_humano:
            sessao._jogar(pessoa.escolher(sessao.estado))
        app.passar_tempo(1000)
        app.desenhar(ecra)
    app.passar_tempo(1000)
    app.desenhar(ecra)
    nome = sessao.nivel.nome if sessao.nivel else f"livre contra {sessao.adversario}"
    return f"{nome}: {len(sessao.jogadas)} jogadas, {sessao.desfecho().titulo}"


def _noutro_processo() -> str:
    """O rival a pensar como no jogo a sério, que é o que mais pode falhar num executável."""
    with ProcessPoolExecutor(max_workers=1) as pensador:
        sessao = Sessao(carregar_regras(), 1, 0, executor=pensador)
        sessao.demonstrar(("minimax", "reactivo"), 1)
        for _ in range(ESPERA_MAXIMA * 20):
            if len(sessao.jogadas) >= 2:
                break
            sessao.passar_tempo(10_000)
            sleep(0.05)
        if len(sessao.jogadas) < 2 or not sessao.noutro_processo:
            raise RuntimeError("O rival não conseguiu pensar noutro processo.")
    return "Rival noutro processo: certo"


def _ensaio() -> list[str]:
    os.environ["SDL_VIDEODRIVER"] = os.environ["SDL_AUDIODRIVER"] = "dummy"
    pygame.init()
    ecra = pygame.display.set_mode((LARGURA, ALTURA))
    modelo, som = carregar_modelo(), Som()
    if modelo is None:
        raise FileNotFoundError("Falta o modelo dos estilos.")
    if som.quantos != len(NOMES):
        raise FileNotFoundError(f"Só há {som.quantos} sons de {len(NOMES)}.")
    # Sem perfil nem partida guardada: um ensaio não mexe no que é de quem joga.
    sessao = Sessao(carregar_regras(), 1, 0, modelo=modelo, perfil=PerfilDoJogador())
    app = App(sessao, carregar("interface")["ms_por_custo"], som)
    linhas = [_noutro_processo()]
    for nivel in NIVEIS:
        sessao.jogar_nivel(nivel, 1)
        linhas.append(_jogar(app, ecra, "utilidade"))
    sessao.jogar_contra("qlearning", 1)
    linhas.append(_jogar(app, ecra, "utilidade"))
    return linhas


def ensaiar() -> int:
    """Devolve 0 se correu tudo bem."""
    try:
        linhas, erro = [*_ensaio(), "Ensaio completo."], 0
    except Exception:
        linhas, erro = [traceback.format_exc(), "O ensaio falhou."], 1
    FICHEIRO.write_text("\n".join(linhas) + "\n", encoding="utf-8")
    return erro
