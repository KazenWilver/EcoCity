"""Abre o jogo: ``python -m ecocity``."""

import argparse
import multiprocessing
import random
import sys

from ecocity.interface.ensaio import ensaiar
from ecocity.interface.janela import main

if __name__ == "__main__":
    multiprocessing.freeze_support()  # no executável, o processo do rival começa por aqui
    leitor = argparse.ArgumentParser(description="EcoCity: constrói uma cidade sustentável.")
    leitor.add_argument("--semente", type=int, help="repete a mesma partida")
    leitor.add_argument("--ensaio", action="store_true", help="joga sozinho, para testar a pasta")
    opcoes = leitor.parse_args()
    if opcoes.ensaio:
        sys.exit(ensaiar())
    semente = opcoes.semente
    main(random.randrange(1_000_000) if semente is None else semente)
