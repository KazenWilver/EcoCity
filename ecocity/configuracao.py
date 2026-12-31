"""Leitura dos parâmetros do jogo e da IA a partir de ficheiros TOML."""

import sys
import tomllib
from pathlib import Path


def _raiz() -> Path:
    """No executável é a pasta do ``.exe``: a configuração fica à vista de quem joga."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[1]


RAIZ = _raiz()
PASTA_CONFIG = RAIZ / "config"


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
