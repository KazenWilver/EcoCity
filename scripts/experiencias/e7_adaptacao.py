"""E7: um jogador fraco, um médio e um forte contra o Minimax, com e sem adaptação."""

from collections import Counter

import numpy as np
import pandas as pd

from ecocity.aprendizagem.desafio import ler_forcas
from ecocity.nucleo.regras import carregar_regras
from scripts.experiencias.comum import (
    AZUL,
    CINZA,
    TINTA_2,
    Tabela,
    com_margem,
    com_sinal,
    eixo_com_virgulas,
    media,
    nova_figura,
    numero,
    referencia,
)
from scripts.medir_adaptacao import PESSOA, PESSOAS, jogar
from scripts.torneio import intervalo

PERGUNTA = "A adaptação ao jogador funciona?"
CASOS = 100  # partidas por linha


def medir(casos: int, grupo) -> list[dict]:
    tarefas = [
        (PESSOA, quem, adapta, semente)
        for semente in range(casos)
        for quem in PESSOAS
        for adapta in (False, True)
    ]
    return [
        {
            "jogador": quem,
            "adaptacao": int(adapta),
            "semente": semente,
            "venceu": int(partida.venceu),
            "margem": partida.margem,
            "desafio": partida.desafio,
            "forca": partida.forca,
            "missoes": len(partida.missoes),
            "cumpridas": sum(cumprida for _, _, cumprida in partida.missoes),
            "soma_dos_alvos": sum(alvo for _, alvo, _ in partida.missoes),
        }
        for (_, quem, adapta, semente), partida in zip(
            tarefas, grupo.map(jogar, tarefas, chunksize=1), strict=True
        )
    ]


def metodo(dados: pd.DataFrame) -> str:
    sementes = dados["semente"].nunique()
    return (
        f"{len(dados)} partidas contra o Minimax, com o mapa vazio no começo: {sementes} por "
        f"linha, sementes 0 a {sementes - 1}. O mesmo jogador simulado joga com e sem adaptação. "
        "O Fraco faz 70 % das jogadas ao acaso, o Médio 20 %, e o Forte procura o maior IDS. A "
        "margem é o IDS do jogador menos o do rival."
    )


def _do_jogador(dados: pd.DataFrame, quem: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    """As partidas sem e com adaptação, pela mesma ordem de sementes."""
    d = dados[dados["jogador"] == quem].sort_values("semente")
    return tuple(d[d["adaptacao"] == n].reset_index(drop=True) for n in (0, 1))


def tabelas(dados: pd.DataFrame) -> list[Tabela]:
    resultado, desafio = [], []
    forcas = [forca.nome for forca in ler_forcas(carregar_regras())]
    for quem in PESSOAS:
        sem, com = _do_jogador(dados, quem)
        ganho, erro = media(com["margem"] - sem["margem"])
        baixo, alto = intervalo(int(com["venceu"].sum()), len(com))
        resultado.append(
            [
                quem,
                com_margem(sem["margem"]),
                com_margem(com["margem"]),
                f"{com_sinal(ganho)} ± {numero(erro)}",
                f"{sem['venceu'].sum()} de {len(sem)}",
                f"{com['venceu'].sum()} de {len(com)} ({numero(baixo, 0)} a {numero(alto, 0)} %)",
            ]
        )
        finais, missoes = Counter(com["forca"]), int(com["missoes"].sum())
        desafio.append(
            [
                quem,
                com_margem(com["desafio"], casas=2),
                " / ".join(str(finais[nome]) for nome in forcas),
                numero(com["soma_dos_alvos"].sum() / max(1, missoes), 0),
                f"{com['cumpridas'].sum()} de {missoes} "
                f"({numero(100 * com['cumpridas'].sum() / max(1, missoes), 0)} %)",
            ]
        )
    colunas = ["Jogador", "Margem sem", "Margem com", "Diferença, partida a partida"]
    colunas += ["Vence sem", "Vence com"]
    acaba = f"Acaba com o rival {' / '.join(forcas)}"
    return [
        Tabela("O resultado com e sem adaptação", colunas, resultado),
        Tabela(
            "O que a adaptação decidiu",
            ["Jogador", "Desafio D no fim", acaba, "Alvo médio das missões", "Cumpridas"],
            desafio,
        ),
    ]


def figuras(dados: pd.DataFrame) -> dict:
    figura, margem, desafio = nova_figura(
        "E7. A adaptação ao jogador, contra o Minimax",
        "Margem no fim: IDS do jogador menos o do rival",
        "Desafio D no fim de cada partida, com adaptação",
        altura=3.4,
        sharey=True,
    )
    acaso = np.random.default_rng(1)
    for y, quem in enumerate(PESSOAS):
        sem, com = _do_jogador(dados, quem)
        for desvio, d, cor in ((-0.14, sem, CINZA), (0.14, com, AZUL)):
            centro, erro = media(d["margem"])
            nome = ("Com adaptação" if cor == AZUL else "Sem adaptação") if y == 0 else None
            margem.errorbar([centro], [y + desvio], xerr=[[erro], [erro]], fmt="o", color=cor,
                            markersize=8, markeredgecolor="white", elinewidth=2, capsize=0,
                            label=nome)  # fmt: skip
            por_cima = cor == CINZA
            margem.annotate(
                numero(centro),
                (centro, y + desvio),
                (0, 7 if por_cima else -7),
                textcoords="offset points",
                ha="center",
                va="bottom" if por_cima else "top",
                fontsize=9,
            )
        espalhar = acaso.uniform(-0.2, 0.2, len(com))
        desafio.scatter(com["desafio"], y + espalhar, s=14, color=CINZA, alpha=0.6, linewidths=0)
        desafio.scatter(
            [com["desafio"].mean()], [y], s=70, color=AZUL, edgecolors="white", zorder=3
        )
    margem.set_yticks(range(len(PESSOAS)), PESSOAS)
    margem.set_ylim(2.6, -0.6)
    margem.margins(x=0.1)
    margem.set_xlim(right=5)
    referencia(margem, 0, "0: empate", vertical=True)
    margem.legend(loc="lower left")
    desafio.set_xlim(-0.05, 1.05)
    eixo_com_virgulas(desafio.xaxis)
    desafio.set_xlabel("Cinzento: uma partida. Azul: a média", color=TINTA_2)
    for eixo in (margem, desafio):
        eixo.grid(axis="y", visible=False)
    return {"": (figura, "Margem com e sem adaptação, e desafio no fim")}
