"""Abre o jogo: ``python -m ecocity``."""

import argparse
import random

from ecocity.interface.app import main

if __name__ == "__main__":
    leitor = argparse.ArgumentParser(description="EcoCity: constrói uma cidade sustentável.")
    leitor.add_argument("--semente", type=int, help="repete as escolhas do rival")
    semente = leitor.parse_args().semente
    main(random.randrange(1_000_000) if semente is None else semente)
