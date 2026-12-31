"""E1: os cinco algoritmos de caminho nas mesmas estradas."""

from dataclasses import replace

import pandas as pd

from ecocity.nucleo.estradas import casas_novas, procurar_estrada
from ecocity.nucleo.regras import Regras, carregar_regras
from ecocity.pesquisa.caminhos import PRIORIDADES
from scripts.comparar_caminhos import CASAS_POR_CIDADE, problemas_de_estrada
from scripts.experiencias.comum import (
    Tabela,
    barras,
    com_margem,
    intervalo_por_sorteio,
    media,
    nova_figura,
    numero,
    tempos,
)

PERGUNTA = "Que algoritmo de caminho é melhor?"
CASOS, SEMENTE = 100, 1  # cidades, com 10 estradas cada
NOMES = {"bfs": "BFS", "dfs": "DFS", "ucs": "UCS", "gulosa": "Gulosa", "a_estrela": "A*"}


def medir_estradas(cidades: int, variantes: list[tuple[str, float]]) -> list[dict]:
    """Cada estrada com cada variante: um algoritmo e o peso da heurística."""
    dados = carregar_regras().dados
    # As cidades são sempre as mesmas, seja qual for o algoritmo escolhido em ia.toml.
    base = Regras(dados | {"pesquisa": {"algoritmo": "a_estrela", "peso_heuristica": 1.0}})
    linhas = []
    for i, (estado, casa) in enumerate(problemas_de_estrada(base, cidades, SEMENTE)):
        optimo = procurar_estrada(estado, 0, casa, "ucs").custo
        for algoritmo, peso in variantes:
            opcoes = {"algoritmo": algoritmo, "peso_heuristica": peso}
            regras = Regras(base.dados | {"pesquisa": opcoes})
            pesquisa = procurar_estrada(replace(estado, regras=regras), 0, casa)
            linhas.append(
                {
                    "cidade": i // CASAS_POR_CIDADE,
                    "estrada": i,
                    "algoritmo": algoritmo,
                    "w": peso,
                    "nos": len(pesquisa.explorados),
                    "custo": pesquisa.custo,
                    "custo_optimo": optimo,
                    # Os custos são inteiros mais o desempate, que nunca chega a meia unidade.
                    "optima": int(pesquisa.custo < optimo + 0.5),
                    "rua_nova": len(casas_novas(estado, pesquisa)),
                    "ms": pesquisa.tempo_ms,
                }
            )
    return linhas


def a_mais(dados: pd.DataFrame) -> tuple[float, float, float]:
    """Percentagem de custo acima do melhor possível, no conjunto das estradas, e a margem."""

    def conta(custo, optimo) -> float:
        return 100 * (custo.sum() / optimo.sum() - 1)

    colunas = ["custo", "custo_optimo"]
    limites = intervalo_por_sorteio(dados, "cidade", colunas, conta)
    return conta(*(dados[c] for c in colunas)), *limites


def linha_da_tabela(nome: str, dados: pd.DataFrame) -> list[str]:
    excesso, baixo, alto = a_mais(dados)
    return [
        nome,
        com_margem(dados["nos"], dados["cidade"]),
        f"{numero(excesso)} % ({numero(baixo)} a {numero(alto)})",
        com_margem(100 * dados["optima"], dados["cidade"]) + " %",
        com_margem(dados["rua_nova"], dados["cidade"]),
        tempos(dados["ms"], 3),
    ]


COLUNAS = ["Nós", "Custo a mais", "Óptimas", "Rua nova (casas)", "Mediana ms (percentil 90)"]


def metodo_das_estradas(dados: pd.DataFrame) -> str:
    return (
        f"{dados['estrada'].nunique()} estradas em {dados['cidade'].nunique()} cidades a meio de "
        f"partidas ao acaso. Semente {SEMENTE}. A margem conta uma média por cidade."
    )


def medir(casos: int, grupo) -> list[dict]:
    # Um processo só, para os tempos não se atrapalharem.
    return medir_estradas(casos, [(algoritmo, 1.0) for algoritmo in PRIORIDADES])


metodo = metodo_das_estradas


def tabelas(dados: pd.DataFrame) -> list[Tabela]:
    linhas = [
        linha_da_tabela(nome.replace("*", "\\*"), dados[dados["algoritmo"] == id_])
        for id_, nome in NOMES.items()
    ]
    return [Tabela("Os cinco algoritmos", ["Algoritmo", *COLUNAS], linhas)]


def figuras(dados: pd.DataFrame) -> dict:
    figura, nos, custo = nova_figura(
        "E1. Trabalho e qualidade de cada algoritmo de caminho",
        "Nós abertos por estrada, em média",
        "Custo acima do melhor possível (%)",
        altura=3.0,
    )
    nomes, por_nome = list(NOMES.values()), [dados[dados["algoritmo"] == a] for a in NOMES]
    medias = [media(d["nos"], d["cidade"]) for d in por_nome]
    centros = [m for m, _ in medias]
    baixos, altos = [m - e for m, e in medias], [m + e for m, e in medias]
    barras(nos, nomes, centros, baixos, altos, [numero(c) for c in centros], "A*")
    centros, baixos, altos = zip(*(a_mais(d) for d in por_nome), strict=True)
    barras(custo, nomes, centros, baixos, altos, [numero(c, 0) for c in centros], "A*")
    return {"": (figura, "Nós e custo de cada algoritmo de caminho")}
