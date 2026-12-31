"""E3: o Minimax com e sem cortes alfa-beta, nas mesmas cidades."""

import numpy as np
import pandas as pd

from scripts.experiencias.comum import (
    AZUL,
    CINZA,
    TINTA_2,
    Tabela,
    com_margem,
    media,
    nova_figura,
    numero,
    tempos,
)
from scripts.medir_minimax import comparar

PERGUNTA = "Quanto poupam os cortes alfa-beta?"
CASOS = 200  # cidades. A semente de cada uma é o seu número
PROFUNDIDADES = (1, 2, 3)


def medir(casos: int, grupo) -> list[dict]:
    tarefas = [(cidade, p) for p in PROFUNDIDADES for cidade in range(casos)]
    return [
        {
            "cidade": cidade,
            "jogadas": profundidade,
            "cortes": int(cortes),
            "nos": nos,
            "ms": ms,
            "valor": valor,
        }
        for (cidade, profundidade), medidas in zip(
            tarefas, grupo.map(comparar, tarefas, chunksize=1), strict=True
        )
        for cortes, (valor, nos, ms) in medidas.items()
    ]


def metodo(dados: pd.DataFrame) -> str:
    cidades = dados["cidade"].nunique()
    return (
        f"{cidades} cidades a meio de uma partida, sementes 0 a {cidades - 1}. Cada uma é "
        "analisada com e sem cortes. Os nós são estados visitados numa jogada do rival, sem o "
        "limite de estados do jogo. Os tempos foram medidos com vários processos ao mesmo tempo: "
        "servem para comparar entre si."
    )


def _lado_a_lado(dados: pd.DataFrame) -> pd.DataFrame:
    """Uma linha por cidade e profundidade, com as duas medições."""
    return dados.pivot(index=["jogadas", "cidade"], columns="cortes").reset_index()


def tabelas(dados: pd.DataFrame) -> list[Tabela]:
    linhas = []
    for jogadas, d in _lado_a_lado(dados).groupby("jogadas"):
        poupa = 100 * (1 - d["nos"][1] / d["nos"][0])
        # O valor passou por um ficheiro de texto: compara-se com uma folga mínima.
        iguais = int(np.isclose(d["valor"][0], d["valor"][1], atol=1e-3).sum())
        linhas.append(
            [
                str(jogadas),
                com_margem(d["nos"][0], casas=0),
                com_margem(d["nos"][1], casas=0),
                f"{com_margem(poupa, casas=0)} %",
                f"{numero(poupa.min(), 0)} a {numero(poupa.max(), 0)} %",
                tempos(d["ms"][0], 0),
                tempos(d["ms"][1], 0),
                f"{iguais} de {len(d)}",
            ]
        )
    colunas = ["Jogadas à frente", "Nós sem cortes", "Nós com cortes", "Poupa, por cidade"]
    colunas += ["Do pior ao melhor caso", "ms sem (percentil 90)", "ms com (percentil 90)"]
    return [Tabela("Com e sem cortes", [*colunas, "Mesmo valor"], linhas)]


def figuras(dados: pd.DataFrame) -> dict:
    figura, nos, poupa = nova_figura(
        "E3. O efeito dos cortes alfa-beta",
        "Estados visitados por decisão, em média",
        "Estados poupados em cada cidade (%)",
        altura=3.4,
    )
    lugares = np.arange(len(PROFUNDIDADES))
    for desvio, cortes, cor, nome in (
        (-0.17, 0, CINZA, "Sem cortes"),
        (0.17, 1, AZUL, "Com cortes"),
    ):
        deste = dados[dados["cortes"] == cortes]
        medias = [media(deste[deste["jogadas"] == p]["nos"]) for p in PROFUNDIDADES]
        centros, margens = zip(*medias, strict=True)
        nos.bar(lugares + desvio, centros, 0.3, yerr=margens, color=cor, label=nome,
                error_kw={"ecolor": TINTA_2, "elinewidth": 1})  # fmt: skip
        for x, centro, margem in zip(lugares + desvio, centros, margens, strict=True):
            nos.annotate(numero(centro, 0), (x, centro + margem), (0, 3),
                         textcoords="offset points", ha="center")  # fmt: skip
    nos.legend(loc="upper left")
    acaso = np.random.default_rng(1)
    for x, (_, d) in enumerate(_lado_a_lado(dados).groupby("jogadas")):
        valores = 100 * (1 - d["nos"][1] / d["nos"][0])
        espalhar = acaso.uniform(-0.18, 0.18, len(valores))
        poupa.scatter(x + espalhar, valores, s=12, color=CINZA, alpha=0.5, linewidths=0)
        poupa.scatter([x], [valores.mean()], s=60, color=AZUL, edgecolors="white", zorder=3)
        poupa.annotate(numero(valores.mean(), 0), (x + 0.22, valores.mean()), va="center")
    poupa.set(xlim=(-0.5, 2.6), ylim=(-5, 100))
    for eixo in (nos, poupa):
        eixo.set_xticks(lugares, PROFUNDIDADES)
        eixo.set_xlabel("Jogadas à frente")
        eixo.grid(axis="x", visible=False)
    return {"": (figura, "Estados visitados pelo Minimax com e sem cortes alfa-beta")}
