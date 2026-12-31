"""Testa o modelo com as partidas de pessoas que jogaram com carta secreta.

Uso: ``python -m scripts.avaliar_pessoas``. Estas partidas nunca entram no treino.
"""

import argparse
import sys
from collections import Counter
from collections.abc import Iterable
from pathlib import Path

from ecocity.aprendizagem.estudo import PASTA, ler_partidas
from ecocity.aprendizagem.modelo import carregar_modelo


def main(argumentos: Iterable[str] | None = None) -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    leitor = argparse.ArgumentParser(description="Avalia o modelo com partidas de pessoas.")
    leitor.add_argument("--pasta", type=Path, default=PASTA)
    pasta = leitor.parse_args(argumentos).pasta
    partidas, modelo = ler_partidas(pasta), carregar_modelo()
    if modelo is None:
        sys.exit("Falta o modelo. Corre primeiro: python -m scripts.treinar")
    if not partidas:
        sys.exit(f'Ainda não há partidas em {pasta}. No jogo, usa "Ajudar o estudo".')
    print(f"Partidas de pessoas: {len(partidas)} {dict(Counter(p.carta for p in partidas))}")
    for turno in modelo.dados["registos"]:
        pares = []
        for partida in partidas:
            if turno in partida.exemplos:
                respostas = modelo.probabilidades(partida.exemplos[turno])
                pares.append((partida.carta, max(respostas, key=respostas.get)))
        certas = sum(carta == resposta for carta, resposta in pares)
        print(f"\nTurno {turno}: acertou {certas} em {len(pares)}")
        for (carta, resposta), quantas in sorted(Counter(pares).items()):
            print(f"  carta {carta:15} resposta {resposta:15} {quantas}")


if __name__ == "__main__":
    main()
