"""E6: todos os presidentes contra todos, com os lados trocados em cada começo."""

import json
from itertools import combinations
from statistics import median

import pandas as pd

from ecocity.agentes.aprendiz import FICHEIRO
from ecocity.agentes.presidentes import AGENTES
from scripts.experiencias.comum import (
    AZUL,
    TINTA_2,
    Tabela,
    com_margem,
    linha_com_margem,
    media,
    nova_figura,
    numero,
    referencia,
    tempos,
)
from scripts.torneio import intervalo, jogar

PERGUNTA = "Que agente joga melhor?"
CASOS = 100  # começos por par. Cada um dá duas partidas, com os lados trocados
NOMES = {id_: nome for id_, (nome, _) in AGENTES.items()}
# Do mais forte para o mais fraco, para o favorito vir primeiro.
ORDEM = ("minimax", "utilidade", "qlearning", "reactivo", "aleatorio")


def medir(casos: int, grupo) -> list[dict]:
    pares = combinations(ORDEM, 2)
    tarefas = [(a, b, s, lado) for a, b in pares for s in range(casos) for lado in (0, 1)]
    return [
        {
            "agente": a,
            "contra": b,
            "semente": semente,
            "lado": lado,
            "pontos": encontro.pontos,
            "ids": encontro.ids[0],
            "ids_contra": encontro.ids[1],
            "rio": encontro.rio,
            "motivo": encontro.motivo,
            "ms_por_jogada": median(encontro.tempos_ms),
        }
        for (a, b, semente, lado), encontro in zip(
            tarefas, grupo.map(jogar, tarefas, chunksize=1), strict=True
        )
    ]


def metodo(dados: pd.DataFrame) -> str:
    sementes = dados["semente"].nunique()
    return (
        f"{len(dados)} partidas: {sementes} começos por par, sementes 0 a {sementes - 1}, cada um "
        "jogado dos dois lados. O treino do Q-learning não viu nenhum. Vencer é ter o IDS mais "
        "alto no fim. O intervalo das vitórias é o de Wilson."
    )


def _pares(dados: pd.DataFrame) -> list[tuple[str, str, pd.DataFrame]]:
    return [
        (a, b, dados[(dados["agente"] == a) & (dados["contra"] == b)])
        for a, b in combinations(ORDEM, 2)
    ]


def _dos_dois_lados(dados: pd.DataFrame) -> pd.DataFrame:
    """Cada partida duas vezes, uma por agente, para somar o que cada um fez."""
    troca = {"agente": "contra", "contra": "agente", "ids": "ids_contra", "ids_contra": "ids"}
    ao_contrario = dados.rename(columns=troca).assign(pontos=1 - dados["pontos"])
    return pd.concat([dados, ao_contrario], ignore_index=True)


def tabelas(dados: pd.DataFrame) -> list[Tabela]:
    linhas = []
    for a, b, d in _pares(dados):
        vitorias, derrotas = int((d["pontos"] == 1).sum()), int((d["pontos"] == 0).sum())
        baixo, alto = intervalo(vitorias, len(d))
        linhas.append(
            [
                f"{NOMES[a]} contra {NOMES[b]}",
                f"{numero(100 * vitorias / len(d))} %",
                f"{numero(baixo)} a {numero(alto)}",
                f"± {numero(media(100.0 * (d['pontos'] == 1), d['semente'])[1])}",
                f"{vitorias} / {len(d) - vitorias - derrotas} / {derrotas}",
                f"{numero(d['ids'].mean())} contra {numero(d['ids_contra'].mean())}",
                com_margem(d["ids"] - d["ids_contra"], d["semente"]),
            ]
        )
    colunas = [
        "Par",
        "Vence",
        "Intervalo de Wilson",
        "Margem por começo",
        "Vitórias / empates / derrotas",
        "IDS médio",
    ]
    nota = (
        "O intervalo de Wilson trata as duas partidas do mesmo começo como independentes. A "
        "margem por começo não, e por isso costuma ser maior."
    )
    pares = Tabela("Par a par", [*colunas, "Diferença de IDS"], linhas, nota)

    todas, linhas = _dos_dois_lados(dados), []
    for agente in ORDEM:
        d = todas[todas["agente"] == agente]
        # O tempo só se mediu ao primeiro de cada par.
        do_agente = dados[dados["agente"] == agente]["ms_por_jogada"]
        linhas.append(
            [
                NOMES[agente],
                f"{numero(100 * (d['pontos'] == 1).mean())} %",
                com_margem(d["ids"], d["semente"]),
                tempos(do_agente, 1) if len(do_agente) else "não medido",
            ]
        )
    colunas = ["Agente", "Vence, no total", "IDS médio", "ms por jogada (percentil 90)"]
    nota = "O tempo é a mediana de cada partida, com vários processos ao mesmo tempo."
    return [pares, Tabela("Classificação", colunas, linhas, nota)]


def figuras(dados: pd.DataFrame) -> dict:
    figura, vence, margem = nova_figura(
        "E6. Torneio entre os cinco presidentes",
        "Partidas que o primeiro vence (%)",
        "IDS do primeiro menos o do segundo",
        altura=4.4,
        sharey=True,
    )
    estilo = {"fmt": "o", "color": AZUL, "markersize": 7, "markeredgecolor": "white"}
    estilo |= {"elinewidth": 2, "capsize": 0}
    nomes = []
    for y, (a, b, d) in enumerate(_pares(dados)):
        nomes.append(f"{NOMES[a]} × {NOMES[b]}")
        vitorias = int((d["pontos"] == 1).sum())
        centro, (baixo, alto) = 100 * vitorias / len(d), intervalo(vitorias, len(d))
        vence.errorbar([centro], [y], xerr=[[centro - baixo], [alto - centro]], **estilo)
        texto = {"textcoords": "offset points", "va": "center", "fontsize": 9}
        vence.annotate(numero(centro), (alto, y), (6, 0), **texto)
        centro, erro = media(d["ids"] - d["ids_contra"], d["semente"])
        margem.errorbar([centro], [y], xerr=[[erro], [erro]], **estilo)
        margem.annotate(numero(centro), (centro + erro, y), (6, 0), **texto)
    vence.set_yticks(range(len(nomes)), nomes)
    vence.set_xlim(0, 118)
    vence.set_xticks(range(0, 101, 25))
    vence.set_ylim(len(nomes) - 0.4, -1)
    referencia(vence, 50, "50: iguais", vertical=True)
    margem.axvline(0, color=TINTA_2, linewidth=1.5, linestyle=(0, (6, 4)), zorder=1)
    margem.margins(x=0.12)
    for eixo in (vence, margem):
        eixo.grid(axis="y", visible=False)
    return {
        "": (figura, "Vitórias e margem de IDS em cada par de agentes"),
        "_curva_q": (_curva(), "Curva de aprendizagem do Q-learning"),
    }


def _curva():
    """A curva que ficou guardada com a tabela do jogo. Não treina outra vez."""
    treino = json.loads(FICHEIRO.read_text(encoding="utf-8"))["curva"]
    figura, eixo = nova_figura(
        "E6. Curva de aprendizagem do Q-learning, contra o Reactivo",
        "Recompensa média em 100 partidas sem exploração",
        largura=6.5,
        altura=3.4,
    )
    partidas, recompensas, erros = (
        [ponto[nome] for ponto in treino] for nome in ("partidas", "recompensa", "erro")
    )
    linha_com_margem(eixo, partidas, recompensas, erros, AZUL)
    eixo.set_xlabel("Partidas de treino")
    eixo.grid(axis="x", visible=False)
    return figura
