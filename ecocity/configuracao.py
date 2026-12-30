"""Leitura dos parâmetros do jogo e da IA a partir de ficheiros TOML."""

import tomllib
from pathlib import Path

PASTA_CONFIG = Path(__file__).resolve().parent.parent / "config"


class ErroConfiguracao(Exception):
    """O ficheiro de configuração não existe ou não é TOML válido."""


def carregar(nome: str, pasta: Path = PASTA_CONFIG) -> dict:
    """Devolve o conteúdo de ``<nome>.toml``, por exemplo ``carregar("ia")``."""
    caminho = pasta / f"{nome}.toml"
    try:
        with caminho.open("rb") as ficheiro:
            return tomllib.load(ficheiro)
    except FileNotFoundError as erro:
        raise ErroConfiguracao(f"Falta o ficheiro {caminho}") from erro
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as erro:
        raise ErroConfiguracao(f"{caminho.name} tem um erro: {erro}") from erro
