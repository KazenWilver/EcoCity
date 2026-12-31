"""E2: o que muda no A* quando a heurística pesa mais ou menos."""

import numpy as np
import pandas as pd

from scripts.comparar_caminhos import PESOS
from scripts.experiencias.comum import (
    AZUL,
    Tabela,
    linha_com_margem,
    media,
    nova_figura,
    numero,
)
from scripts.experiencias.e1_caminhos import (
    COLUNAS,
    a_mais,
    linha_da_tabela,
    medir_estradas,
    metodo_das_estradas,
)

PERGUNTA = "Que efeito tem o peso `w` da heurística no A\\*?"
CASOS = 100  # cidades, as mesmas da E1


def medir(casos: int, grupo) -> list[dict]:
    return medir_estradas(casos, [("a_estrela", peso) for peso in PESOS])


metodo = metodo_das_estradas


def tabelas(dados: pd.DataFrame) -> list[Tabela]:
    linhas = [linha_da_tabela(f"w = {numero(w, 1)}", d) for w, d in dados.groupby("w")]
    nota = "Com w = 0, o A\\* é o UCS. Com w até 1, a heurística nunca exagera e o custo é o menor."
    return [Tabela("A\\* com seis pesos", ["Peso", *COLUNAS], linhas, nota)]


def figuras(dados: pd.DataFrame) -> dict:
    figura, nos, custo = nova_figura(
        "E2. O peso da heurística no A*",
        "Nós abertos por estrada, em média",
        "Custo acima do melhor possível (%)",
        altura=3.2,
    )
    por_peso = list(dados.groupby("w"))
    pesos = [w for w, _ in por_peso]
    medias = [media(d["nos"], d["cidade"]) for _, d in por_peso]
    linha_com_margem(nos, pesos, [m for m, _ in medias], [e for _, e in medias], AZUL)
    centros, baixos, altos = np.array([a_mais(d) for _, d in por_peso]).T
    folgas = np.maximum(0, [centros - baixos, altos - centros])
    linha_com_margem(custo, pesos, centros, folgas, AZUL)
    for eixo in (nos, custo):
        eixo.set_xlabel("Peso w")
        eixo.set_ylim(bottom=-0.02 * eixo.get_ylim()[1])
        eixo.set_xticks(range(6))
        eixo.grid(axis="x", visible=False)
    return {"": (figura, "Nós e custo do A* conforme o peso da heurística")}
