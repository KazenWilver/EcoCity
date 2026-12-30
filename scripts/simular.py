"""Joga uma partida sem janela e mostra-a na consola.

Uso: ``python -m scripts.simular --semente 7``
"""

import argparse
import sys
from dataclasses import astuple, fields

from ecocity.agentes.aleatorio import Aleatorio
from ecocity.nucleo.indicadores import Indicadores, ids, indicadores
from ecocity.nucleo.partida import jogar
from ecocity.nucleo.regras import carregar_regras


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    leitor = argparse.ArgumentParser(description="Joga uma partida entre dois agentes aleatórios.")
    leitor.add_argument("--semente", type=int, default=1)
    semente = leitor.parse_args().semente

    regras = carregar_regras()
    presidentes = (Aleatorio(f"{semente}-a"), Aleatorio(f"{semente}-b"))
    print("turno   rio   saldo 1  IDS 1   saldo 2  IDS 2")
    for estado in jogar(regras, presidentes):
        if estado.jogador == 0:  # início de turno ou fim da partida
            s1, s2 = (c.saldo for c in estado.cidades)
            print(
                f"{estado.turno:5} {estado.rio:5.1f}  {s1:8} {ids(estado, 0):6.1f}"
                f"  {s2:8} {ids(estado, 1):6.1f}"
            )

    print()
    notas = [astuple(indicadores(estado, j)) for j in (0, 1)]
    for campo, nota_1, nota_2 in zip(fields(Indicadores), *notas, strict=True):
        print(f"{campo.name:15} {nota_1:6.1f} {nota_2:6.1f}")
    vencedor = estado.resultado.vencedor
    quem = "ninguém ganha" if vencedor is None else f"ganha a cidade {vencedor + 1}"
    print(f"\n{estado.resultado.motivo}: {quem}")


if __name__ == "__main__":
    main()
