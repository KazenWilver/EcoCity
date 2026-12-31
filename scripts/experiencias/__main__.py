"""Mede as sete experiências e faz todas as tabelas e gráficos do relatório.

Uso: ``python -m scripts.experiencias``. Só algumas: ``python -m scripts.experiencias e1 e4``.
Com ``--desenhar``, não mede: refaz as tabelas e os gráficos a partir das medições guardadas.
Com ``--rapido``, mede um décimo dos casos e guarda à parte, para não estragar os do relatório.
"""

import argparse
import sys
from collections.abc import Iterable
from importlib import import_module
from multiprocessing import Pool, cpu_count
from pathlib import Path
from time import perf_counter

import pandas as pd
from matplotlib import pyplot

from ecocity.configuracao import RAIZ

EXPERIENCIAS = {
    "e1": "e1_caminhos",
    "e2": "e2_peso",
    "e3": "e3_cortes",
    "e4": "e4_csp",
    "e5": "e5_classificador",
    "e6": "e6_torneio",
    "e7": "e7_adaptacao",
}
RAPIDO = RAIZ / "build" / "experiencias"
AVISO = "<!-- Feito por `python -m scripts.experiencias`. Não editar à mão. -->"


def _modulo(id_: str):
    return import_module(f"scripts.experiencias.{EXPERIENCIAS[id_]}")


def _pastas(rapido: bool) -> tuple[Path, Path, str]:
    """Onde ficam os resultados e as figuras, e o caminho de uns para as outras."""
    if rapido:
        return RAPIDO, RAPIDO / "figuras", "figuras"
    return RAIZ / "docs" / "resultados", RAIZ / "docs" / "figuras", "../figuras"


def _medir(id_: str, resultados: Path, rapido: bool, processos: int) -> None:
    modulo, comeco = _modulo(id_), perf_counter()
    casos = max(6, modulo.CASOS // 10) if rapido else modulo.CASOS
    with Pool(processos) as grupo:
        linhas = modulo.medir(casos, grupo)
    destino = resultados / "dados" / f"{EXPERIENCIAS[id_]}.csv"
    destino.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(linhas).to_csv(destino, index=False, float_format="%.6g", lineterminator="\n")
    print(f"{id_}: {len(linhas)} medições em {perf_counter() - comeco:.0f} s", flush=True)


def _escrever(resultados: Path, figuras: Path, ate_as_figuras: str) -> None:
    """Refaz o documento inteiro com as medições que existirem."""
    figuras.mkdir(parents=True, exist_ok=True)
    texto = [AVISO, "", "# Resultados das experiências", ""]
    texto.append("Cada ± e cada intervalo é uma margem de erro a 95 %. O significado está em")
    texto.append("`DECISOES.md`, secção 16. As medições, uma a uma, estão em `dados/`.")
    for id_, nome in EXPERIENCIAS.items():
        ficheiro = resultados / "dados" / f"{nome}.csv"
        if not ficheiro.exists():
            continue
        modulo, dados = _modulo(id_), pd.read_csv(ficheiro)
        texto += ["", f"## {id_.upper()}. {modulo.PERGUNTA}", "", modulo.metodo(dados)]
        for tabela in modulo.tabelas(dados):
            texto += ["", tabela.em_markdown()]
        for sufixo, (figura, legenda) in modulo.figuras(dados).items():
            imagem = f"{nome}{sufixo}.png"
            figura.savefig(figuras / imagem, dpi=160)
            pyplot.close(figura)
            texto += ["", f"![{legenda}]({ate_as_figuras}/{imagem})"]
    documento = resultados / "RESULTADOS.md"
    documento.write_text("\n".join(texto) + "\n", encoding="utf-8", newline="\n")
    print(f"Tabelas em {documento}\nGráficos em {figuras}")


def main(argumentos: Iterable[str] | None = None) -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    leitor = argparse.ArgumentParser(description="Faz as experiências do relatório.")
    leitor.add_argument("quais", nargs="*", help=", ".join(EXPERIENCIAS))
    leitor.add_argument("--desenhar", action="store_true", help="não mede, só refaz")
    leitor.add_argument("--rapido", action="store_true", help="um décimo dos casos, à parte")
    # Metade dos processadores: com todos ocupados, os tempos medidos subiam.
    leitor.add_argument("--processos", type=int, default=max(1, cpu_count() // 2))
    opcoes = leitor.parse_args(argumentos)
    if estranhas := set(opcoes.quais) - set(EXPERIENCIAS):
        leitor.error(f"não existe {estranhas.pop()!r}. Usa: {', '.join(EXPERIENCIAS)}")
    resultados, figuras, ate_as_figuras = _pastas(opcoes.rapido)
    # Carrega tudo já: um erro no código aparece agora, e não ao fim de meia hora a medir.
    for id_ in EXPERIENCIAS:
        _modulo(id_)
    if not opcoes.desenhar:
        for id_ in opcoes.quais or EXPERIENCIAS:
            _medir(id_, resultados, opcoes.rapido, opcoes.processos)
    _escrever(resultados, figuras, ate_as_figuras)


if __name__ == "__main__":
    main()
