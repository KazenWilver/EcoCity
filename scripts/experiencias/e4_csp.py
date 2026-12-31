"""E4: cada ajuda do CSP, os conflitos mínimos e o OR-Tools, nos mesmos planos."""

import random
from time import perf_counter

import numpy as np
import pandas as pd

from ecocity.csp.conflitos import conflitos_minimos
from ecocity.csp.resolvedor import resolver
from ecocity.nucleo.regras import carregar_regras
from scripts.arbitro_csp import resolver_com_ortools
from scripts.comparar_csp import AJUDAS, EDIFICIOS, MAX_NOS, MAX_PASSOS, casos_de_plano
from scripts.experiencias.comum import (
    AZUL,
    CINZA,
    Tabela,
    com_margem,
    nova_figura,
    numero,
    tempos,
)
from scripts.torneio import intervalo

PERGUNTA = "Que técnica de CSP mais ajuda?"
CASOS, SEMENTE = 200, 1
CONFLITOS, ARBITRO = "conflitos mínimos", "OR-Tools"


def medir(casos: int, grupo) -> list[dict]:
    # Um processo só, para os tempos não se atrapalharem.
    regras, linhas = carregar_regras(), []
    longe = regras["csp"]["distancia_poluentes"]
    for i, (estado, tipos, problema) in enumerate(casos_de_plano(regras, casos, SEMENTE)):
        comeco = perf_counter()
        possivel = resolver_com_ortools(estado, 0, tipos, longe) is not None
        ms = 1000 * (perf_counter() - comeco)
        plano = {"plano": i, "possivel": int(possivel)}
        linhas.append(plano | {"tecnica": ARBITRO, "certo": 1, "ms": ms})
        for nome, ligadas in AJUDAS.items():
            ajudas = {a: a in ligadas for a in ("mrv", "forward_checking", "ac3")}
            r = resolver(problema, **ajudas, max_nos=MAX_NOS)
            certo = not r.desistiu and (r.solucao is not None) == possivel
            medida = {"nos": r.nos, "retrocessos": r.retrocessos, "ms": r.tempo_ms}
            linhas.append(plano | {"tecnica": nome, "certo": int(certo)} | medida)
        local = conflitos_minimos(problema, random.Random(f"{SEMENTE}-{i}"), MAX_PASSOS)
        # Sem solução, nunca dão uma resposta certa: só se cansam.
        medida = {"nos": local.passos, "ms": local.tempo_ms}
        certo = int(local.solucao is not None)
        linhas.append(plano | {"tecnica": CONFLITOS, "certo": certo} | medida)
    return linhas


def metodo(dados: pd.DataFrame) -> str:
    planos = dados.drop_duplicates("plano")
    return (
        f"{len(planos)} planos de {EDIFICIOS} edifícios sorteados, em cidades a meio de partidas "
        f"ao acaso. Semente {SEMENTE}. O OR-Tools é o árbitro: {planos['possivel'].sum()} têm "
        f"solução e {(1 - planos['possivel']).sum()} não. Desiste-se ao fim de "
        f"{numero(MAX_NOS, 0)} nós, e isso conta como errado."
    )


def tabelas(dados: pd.DataFrame) -> list[Tabela]:
    resultado = []
    for possivel, titulo in ((1, "Planos com solução"), (0, "Planos sem solução")):
        linhas = []
        for tecnica in (*AJUDAS, CONFLITOS, ARBITRO):
            d = dados[(dados["possivel"] == possivel) & (dados["tecnica"] == tecnica)]
            certos, sem_nos = int(d["certo"].sum()), tecnica == ARBITRO
            baixo, alto = intervalo(certos, len(d))
            linhas.append(
                [
                    tecnica,
                    "–" if sem_nos else com_margem(d["nos"]),
                    "–" if sem_nos else numero(d["nos"].median(), 0),
                    "–" if sem_nos or tecnica == CONFLITOS else com_margem(d["retrocessos"]),
                    tempos(d["ms"]),
                    f"{certos} de {len(d)} ({numero(baixo, 0)} a {numero(alto, 0)} %)",
                ]
            )
        colunas = ["Técnica", "Nós, média", "Nós, mediana", "Retrocessos"]
        colunas += ["Mediana ms (percentil 90)", "Respostas certas"]
        nota = (
            f"Nos conflitos mínimos contam-se valores mudados, até {MAX_PASSOS}. O tempo do "
            "OR-Tools inclui construir o modelo."
        )
        # A nota serve às duas tabelas: basta na última.
        resultado.append(Tabela(titulo, colunas, linhas, "" if possivel else nota))
    return resultado


def figuras(dados: pd.DataFrame) -> dict:
    figura, *eixos = nova_figura(
        "E4. Nós que cada ajuda do CSP precisa de experimentar",
        "Planos com solução",
        "Planos sem solução: provar que é impossível",
        altura=3.6,
        sharey=True,
    )
    acaso = np.random.default_rng(1)
    for eixo, possivel in zip(eixos, (1, 0), strict=True):
        for y, tecnica in enumerate(AJUDAS):
            nos = dados[(dados["possivel"] == possivel) & (dados["tecnica"] == tecnica)]["nos"]
            espalhar = acaso.uniform(-0.22, 0.22, len(nos))
            eixo.scatter(nos, y + espalhar, s=12, color=CINZA, alpha=0.5, linewidths=0)
            eixo.scatter([nos.mean()], [y], s=60, color=AZUL, edgecolors="white", zorder=3)
            eixo.annotate(numero(nos.mean()), (nos.mean(), y - 0.27), ha="center", va="bottom")
        eixo.set_xscale("symlog", linthresh=1)
        eixo.set_xlim(-0.3, 60_000)
        eixo.set_xticks([0, 1, 10, 100, 1000, 10_000], ["0", "1", "10", "100", "1000", "10 000"])
        eixo.set_xlabel("Nós, em escala logarítmica. Cinzento: um plano. Azul: a média")
        eixo.grid(axis="y", visible=False)
    eixos[0].set_yticks(range(len(AJUDAS)), AJUDAS)
    eixos[0].invert_yaxis()
    return {"": (figura, "Nós experimentados por cada ajuda do CSP")}
