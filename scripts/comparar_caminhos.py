"""Mede os cinco algoritmos e o peso da heurística em cidades aleatórias.

Uso: ``python -m scripts.comparar_caminhos --cidades 100``
"""

import argparse
import random
import sys
from dataclasses import replace
from statistics import mean, median

from ecocity.agentes.aleatorio import Aleatorio
from ecocity.nucleo.estado import Estado
from ecocity.nucleo.estradas import casas_novas, contar_casas_novas, procurar_estrada
from ecocity.nucleo.mapa import Casa
from ecocity.nucleo.partida import jogar
from ecocity.nucleo.regras import Regras, carregar_regras
from ecocity.pesquisa.caminhos import PRIORIDADES

PESOS = (0, 0.5, 1, 1.5, 2, 5)
CASAS_POR_CIDADE = 10


def problemas_de_estrada(regras: Regras, cidades: int, semente: int) -> list[tuple[Estado, Casa]]:
    """Casas ao acaso, cada uma num momento ao acaso de uma partida."""
    acaso = random.Random(semente)
    problemas = []
    for i in range(cidades):
        presidentes = (Aleatorio(f"{semente}-{i}-a"), Aleatorio(f"{semente}-{i}-b"))
        partida = [e for e in jogar(regras, presidentes) if not e.resultado]
        estado = acaso.choice(partida)
        casas = sorted(contar_casas_novas(estado, 0))
        problemas += [(estado, casa) for casa in acaso.sample(casas, CASAS_POR_CIDADE)]
    return problemas


def _linha(nome: str, problemas, algoritmo: str, peso: float, optimos: list[float]) -> str:
    nos, novas, tempos, custos = [], [], [], []
    for estado, casa in problemas:
        opcoes = {"algoritmo": algoritmo, "peso_heuristica": peso}
        regras = Regras(estado.regras.dados | {"pesquisa": opcoes})
        pesquisa = procurar_estrada(replace(estado, regras=regras), 0, casa)
        nos.append(len(pesquisa.explorados))
        novas.append(len(casas_novas(estado, pesquisa)))
        custos.append(pesquisa.custo)
        tempos.append(pesquisa.tempo_ms)
    # Os custos são inteiros mais o desempate, que nunca chega a meia unidade.
    certos = mean(c < o + 0.5 for c, o in zip(custos, optimos, strict=True))
    excesso = sum(custos) / sum(optimos) - 1
    return (
        f"{nome:10} {mean(nos):6.1f} {mean(custos):7.1f} {excesso:+9.1%} {certos:8.0%}"
        f" {mean(novas):9.2f} {median(tempos):8.3f}"
    )


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    leitor = argparse.ArgumentParser(description="Compara os algoritmos de caminho.")
    leitor.add_argument("--cidades", type=int, default=100)
    leitor.add_argument("--semente", type=int, default=1)
    opcoes = leitor.parse_args()

    dados = carregar_regras().dados
    # As cidades são sempre as mesmas, seja qual for o algoritmo escolhido em ia.toml.
    regras = Regras(dados | {"pesquisa": {"algoritmo": "a_estrela", "peso_heuristica": 1.0}})
    problemas = problemas_de_estrada(regras, opcoes.cidades, opcoes.semente)
    optimos = [procurar_estrada(estado, 0, casa, "ucs").custo for estado, casa in problemas]

    print(f"{len(problemas)} estradas em {opcoes.cidades} cidades, semente {opcoes.semente}\n")
    cabecalho = "   nós   custo  a mais   óptimos  rua nova  mediana ms"
    print(f"{'algoritmo':10} {cabecalho}")
    for algoritmo in PRIORIDADES:
        print(_linha(algoritmo, problemas, algoritmo, 1.0, optimos))
    print(f"\n{'A* com w':10} {cabecalho}")
    for peso in PESOS:
        print(_linha(f"w = {peso}", problemas, "a_estrela", peso, optimos))


if __name__ == "__main__":
    main()
