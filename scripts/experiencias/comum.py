"""O que as experiências partilham: margens de erro, tabelas e estilo dos gráficos."""

from collections.abc import Callable
from dataclasses import dataclass
from math import sqrt

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
from matplotlib import pyplot  # noqa: E402

Z = 1.96  # 95 %
SORTEIOS = 1000  # do bootstrap
# Cores com contraste suficiente entre si para quem não distingue bem as cores.
AZUL, LARANJA, VERDE, AMARELO = "#257de0", "#f47230", "#00b894", "#f2a600"
CINZA, TINTA, TINTA_2, GRELHA, EIXO = "#a8a8a8", "#191919", "#666666", "#e7e7e7", "#c2c2c2"


@dataclass(frozen=True)
class Tabela:
    titulo: str
    colunas: list[str]
    linhas: list[list[str]]
    nota: str = ""

    def em_markdown(self) -> str:
        def linha(celulas: list[str]) -> str:
            return "| " + " | ".join(celulas) + " |"

        texto = [f"**{self.titulo}**", "", linha(self.colunas)]
        texto.append("|---|" + "--:|" * (len(self.colunas) - 1))
        texto += [linha(celulas) for celulas in self.linhas]
        return "\n".join(texto + (["", self.nota] if self.nota else []))


def numero(valor: float, casas: int = 1) -> str:
    """Com vírgula decimal, e espaço a separar os milhares."""
    valor = round(valor, casas) + 0.0  # sem isto, um quase zero saía "−0"
    return f"{valor:,.{casas}f}".replace(",", " ").replace(".", ",").replace("-", "−")


def com_sinal(valor: float, casas: int = 1) -> str:
    return ("+" if valor > 0 else "") + numero(valor, casas)


def media(valores: pd.Series, grupos: pd.Series | None = None) -> tuple[float, float]:
    """Média e margem a 95 %.

    Casos do mesmo grupo parecem-se: dez estradas da mesma cidade não são dez provas
    independentes. Com ``grupos``, a margem conta uma média por grupo.
    """
    unidades = valores if grupos is None else valores.groupby(grupos.to_numpy()).mean()
    if len(unidades) < 2:
        return float(valores.mean()), float("nan")
    return float(valores.mean()), Z * float(unidades.std()) / sqrt(len(unidades))


def com_margem(valores: pd.Series, grupos: pd.Series | None = None, casas: int = 1) -> str:
    centro, margem = media(valores, grupos)
    return f"{numero(centro, casas)} ± {numero(margem, casas)}"


def intervalo_por_sorteio(
    dados: pd.DataFrame, grupo: str, colunas: list[str], conta: Callable[..., float]
) -> tuple[float, float]:
    """*Bootstrap*: sorteia os grupos com reposição e vê entre que valores fica a conta."""
    acaso = np.random.default_rng(1)
    linhas = list(dados.reset_index(drop=True).groupby(grupo).indices.values())
    valores = [dados[coluna].to_numpy() for coluna in colunas]
    # Com grupos do mesmo tamanho, uma tabela de linhas é muito mais rápida do que uma lista.
    certinhos = len({len(grupo) for grupo in linhas}) == 1
    linhas = np.array(linhas) if certinhos else linhas
    contas = []
    for sorteados in acaso.integers(len(linhas), size=(SORTEIOS, len(linhas))):
        if certinhos:
            quais = linhas[sorteados].ravel()
        else:
            quais = np.concatenate([linhas[i] for i in sorteados])
        contas.append(conta(*(v[quais] for v in valores)))
    baixo, alto = np.percentile(contas, [2.5, 97.5])
    return float(baixo), float(alto)


def tempos(valores: pd.Series, casas: int = 2) -> str:
    """Mediana e, entre parênteses, o tempo que só um caso em dez passa."""
    return f"{numero(valores.median(), casas)} ({numero(valores.quantile(0.9), casas)})"


def nova_figura(titulo: str, *paineis: str, altura: float = 3.6, largura: float = 8.5, **opcoes):
    """Uma figura com um painel por subtítulo, sem molduras nem grelhas fortes."""
    pyplot.rcParams.update(
        {
            "font.family": ["Segoe UI", "DejaVu Sans"],
            "font.size": 9.5,
            "text.color": TINTA,
            "axes.edgecolor": EIXO,
            "axes.labelcolor": TINTA_2,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.axisbelow": True,
            "axes.grid": True,
            "grid.color": GRELHA,
            "grid.linewidth": 0.8,
            "xtick.color": TINTA_2,
            "ytick.color": TINTA_2,
            "xtick.major.size": 0,
            "ytick.major.size": 0,
            "legend.frameon": False,
        }
    )
    figura, eixos = pyplot.subplots(
        1, len(paineis), figsize=(largura, altura), layout="constrained", squeeze=False, **opcoes
    )
    figura.suptitle(titulo, x=0.01, ha="left", fontsize=12, fontweight="bold")
    for eixo, subtitulo in zip(eixos[0], paineis, strict=True):
        eixo.set_title(subtitulo, loc="left", fontsize=9.5, color=TINTA_2)
    return figura, *eixos[0]


def barras(eixo, nomes, centros, baixos, altos, textos, destaque: str = "") -> None:
    """Barras deitadas com a margem de erro. Só a de ``destaque`` tem cor forte."""
    cores = [AZUL if nome == destaque else CINZA for nome in nomes]
    folgas = [[max(0, c - b) for c, b in zip(centros, baixos, strict=True)],
              [max(0, a - c) for c, a in zip(centros, altos, strict=True)]]  # fmt: skip
    eixo.barh(nomes, centros, height=0.55, color=cores, xerr=folgas,
              error_kw={"ecolor": TINTA_2, "elinewidth": 1})  # fmt: skip
    for i, (alto, texto) in enumerate(zip(altos, textos, strict=True)):
        eixo.annotate(texto, (alto, i), (6, 0), textcoords="offset points", va="center")
    eixo.invert_yaxis()
    eixo.grid(axis="y", visible=False)
    eixo.margins(x=0.18)
    eixo.set_xlim(left=0)


def linha_com_margem(eixo, x, centros, margens, cor: str, nome: str = "") -> None:
    """Uma linha com um ponto por medição e a margem de erro de cada um."""
    eixo.errorbar(x, centros, yerr=margens, color=cor, linewidth=2, marker="o", markersize=7,
                  markeredgecolor="white", markeredgewidth=1.2, elinewidth=1.2, capsize=0,
                  label=nome or None)  # fmt: skip


def eixo_com_virgulas(eixo) -> None:
    """Uma casa decimal, com vírgula como no resto do relatório."""
    eixo.set_major_formatter(lambda valor, _: numero(valor))


def referencia(eixo, valor: float, texto: str, *, vertical=False, lugar: float = 1) -> None:
    """Uma meta ou um ponto de comparação, a tracejado.

    ``lugar`` diz onde acaba o nome, de 0 a 1, para não ficar em cima dos dados.
    """
    estilo = {"color": TINTA_2, "linewidth": 1.5, "linestyle": (0, (6, 4)), "zorder": 1}
    if vertical:
        eixo.axvline(valor, **estilo)
        onde, desvio, alinhar = (valor, 1), (4, -2), {"ha": "left", "va": "top"}
        coordenadas = eixo.get_xaxis_transform()
    else:
        eixo.axhline(valor, **estilo)
        onde, desvio, alinhar = (lugar, valor), (0, 4), {"ha": "right", "va": "bottom"}
        coordenadas = eixo.get_yaxis_transform()
    eixo.annotate(texto, onde, desvio, xycoords=coordenadas, textcoords="offset points",
                  color=TINTA_2, fontsize=8.5, **alinhar)  # fmt: skip
