"""Joga as partidas etiquetadas e guarda-as em ``dados/estilos.csv``.

Uso: ``python -m scripts.gerar_dados``. Cada partida tem a sua semente, por isso o ficheiro
sai sempre igual.
"""

import argparse
import sys
from collections.abc import Iterable
from functools import cache
from multiprocessing import Pool, cpu_count
from pathlib import Path
from statistics import mean
from time import perf_counter

from ecocity.aprendizagem.dados import FICHEIRO, NUMEROS, guardar, jogar_partida, sortear_comeco
from ecocity.logica.conhecimento import carregar_base
from ecocity.nucleo.regras import carregar_regras


@cache
def _jogo():
    regras = carregar_regras()
    return regras, carregar_base(regras)


def _jogar(numero: int):
    return jogar_partida(*_jogo(), numero)


def main(argumentos: Iterable[str] | None = None) -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    leitor = argparse.ArgumentParser(description="Gera partidas com estilo conhecido.")
    leitor.add_argument("--ficheiro", type=Path, default=FICHEIRO)
    leitor.add_argument("--processos", type=int, default=max(1, cpu_count() - 2))
    opcoes = leitor.parse_args(argumentos)
    comeco = perf_counter()
    numeros = [numero for conjunto in NUMEROS.values() for numero in conjunto]
    with Pool(opcoes.processos) as grupo:
        partidas = grupo.map(_jogar, numeros, chunksize=4)
    guardar((e for exemplos, _ in partidas for e in exemplos), opcoes.ficheiro)
    total = sum(len(exemplos) for exemplos, _ in partidas)
    segundos = perf_counter() - comeco
    print(f"{len(partidas)} partidas, {total} exemplos em {opcoes.ficheiro} ({segundos:.0f} s)")

    turnos = carregar_regras().turnos
    # Uma pessoa começa sempre com o mapa vazio: só essas partidas servem de comparação.
    vazias = [
        n for numero, (_, n) in zip(numeros, partidas, strict=True) if sortear_comeco(numero)[1]
    ]
    curva = [mean(n[t] for n in vazias if len(n) > t) for t in range(turnos)]
    print(f"IDS médio por turno em {len(vazias)} partidas, para [desafio] em ia.toml:")
    print([round(v) for v in curva])


if __name__ == "__main__":
    main()
