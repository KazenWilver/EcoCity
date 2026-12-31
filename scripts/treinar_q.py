"""Treina o presidente Q-learning, mostra a curva e confirma a tabela guardada.

Uso: ``python -m scripts.treinar_q``. Com ``--guardar``, substitui ``modelos/q.json``.
Com ``--figura``, desenha a curva guardada, sem treinar.
"""

import argparse
import json
import sys
from collections.abc import Iterable
from functools import cache, partial
from math import sqrt
from multiprocessing import Pool, cpu_count
from pathlib import Path
from random import Random
from statistics import mean, stdev
from time import perf_counter

from ecocity.agentes.aprendiz import AREAS, FICHEIRO, descrever_tabela
from ecocity.aprendizagem.ambiente import CidadeEnv
from ecocity.aprendizagem.qlearning import Passo, Tabela, treinar, viver
from ecocity.aprendizagem.situacao import QUANTAS
from ecocity.logica.conhecimento import carregar_base
from ecocity.nucleo.regras import carregar_regras

# O torneio usa as sementes a partir de 0. Nenhum destes começos lá aparece.
TREINO = 1_000_000
# Só começos sorteados, dos dois lados. Com o mapa vazio e sem exploração, era sempre
# a mesma partida.
AVALIACAO = [(semente, lado) for semente in range(2_000_000, 2_000_050) for lado in (0, 1)]
PONTOS = 10  # quantas vezes pára para avaliar
FIGURA = Path(__file__).resolve().parents[1] / "docs" / "figuras" / "curva_q.png"


@cache
def _mundo(estimar: bool) -> CidadeEnv:
    regras = carregar_regras()
    return CidadeEnv(regras.estimadas if estimar else regras, carregar_base(regras))


def _treinar_uma(numero: int, tabela: Tabela, epsilon: float) -> list[Passo]:
    """No treino, os trajectos dos cidadãos são estimados, para ser mais rápido."""
    return viver(_mundo(True), tabela, Random(f"q-{numero}"), epsilon, TREINO + numero)


def _avaliar_uma(comeco: tuple[int, int], tabela: Tabela) -> tuple[float, bool]:
    """Recompensa total e se venceu, com as regras completas e sem exploração."""
    mundo, (semente, lado) = _mundo(False), comeco
    opcoes = {"lado": lado, "vazio": False}
    passos = viver(mundo, tabela, Random(f"q-{semente}-{lado}"), 0, semente, opcoes)
    return sum(p.recompensa for p in passos), mundo.estado.resultado.vencedor == mundo.lado


def _avaliar(grupo, tabela: Tabela, partidas: int) -> dict:
    jogadas = grupo.map(partial(_avaliar_uma, tabela=tabela), AVALIACAO, chunksize=4)
    recompensas = [r for r, _ in jogadas]
    return {
        "partidas": partidas,
        "recompensa": round(mean(recompensas), 2),
        "erro": round(1.96 * stdev(recompensas) / sqrt(len(jogadas)), 2),  # a 95 %
        "vitorias": sum(v for _, v in jogadas),
    }


def _treinar(opcoes: dict, processos: int) -> dict:
    """O conteúdo do ficheiro: a tabela, o que ela quer dizer e como foi treinada."""
    tabela, curva = Tabela(len(AREAS)), []
    cada = opcoes["partidas"] // PONTOS
    with Pool(processos) as grupo:

        def jogar(tabela: Tabela, epsilon: float, numeros: range) -> list[list[Passo]]:
            uma = partial(_treinar_uma, tabela=tabela, epsilon=epsilon)
            return grupo.map(uma, numeros, chunksize=4)

        def medir(partidas: int) -> None:
            curva.append(ponto := _avaliar(grupo, tabela, partidas))
            print(
                f"{partidas:9}  {ponto['recompensa']:+9.1f} ± {ponto['erro']:.1f}"
                f"{ponto['vitorias']:10} %{len(tabela.estados):12}",
                flush=True,
            )

        print("\n partidas     recompensa   vitórias   situações")
        medir(0)
        nomes = ("partidas", "ronda", "epsilon", "alfa", "gama")
        for feitas in treinar(tabela, jogar, **{nome: opcoes[nome] for nome in nomes}):
            if feitas % cada == 0:
                medir(feitas)
    passos = sum(sum(tabela.visitas(e)) for e in tabela.estados)
    return descrever_tabela(opcoes) | {
        "treino": {nome: opcoes[nome] for nome in (*nomes, "castigo")} | {"passos": passos},
        "curva": curva,
        "tabela": {
            str(e): {
                "notas": [round(n, 3) for n in tabela.notas(e)],
                "visitas": list(tabela.visitas(e)),
            }
            for e in tabela.estados
        },
    }


def _mostrar(dados: dict) -> None:
    visitas = [n for linha in dados["tabela"].values() for n in linha["visitas"]]
    situacoes, pares = len(dados["tabela"]), sum(n > 0 for n in visitas)
    total = QUANTAS * len(AREAS)
    print(f"\nSituações visitadas: {situacoes} de {QUANTAS} ({100 * situacoes / QUANTAS:.0f} %)")
    print(f"Notas experimentadas: {pares} de {total} ({100 * pares / total:.0f} %)")
    print(f"Jogadas no treino: {dados['treino']['passos']}")


def _desenhar(curva: list[dict]) -> None:
    import matplotlib

    matplotlib.use("Agg")
    from matplotlib import pyplot

    x = [p["partidas"] for p in curva]
    y = [p["recompensa"] for p in curva]
    figura, eixos = pyplot.subplots(figsize=(7, 4))
    baixo = [p["recompensa"] - p["erro"] for p in curva]
    alto = [p["recompensa"] + p["erro"] for p in curva]
    eixos.fill_between(x, baixo, alto, alpha=0.2, linewidth=0, label="Margem de erro (95 %)")
    eixos.plot(x, y, marker="o", label="Recompensa média")
    eixos.set_xlabel("Partidas de treino")
    eixos.set_ylabel("Recompensa por partida")
    eixos.set_title(f"Q-learning contra o Reactivo, {len(AVALIACAO)} partidas sem exploração")
    eixos.spines[["top", "right"]].set_visible(False)
    eixos.grid(axis="y", alpha=0.3)
    eixos.legend(frameon=False, loc="lower right")
    FIGURA.parent.mkdir(parents=True, exist_ok=True)
    figura.savefig(FIGURA, dpi=150, bbox_inches="tight")
    print(f"Curva em {FIGURA}")


def main(argumentos: Iterable[str] | None = None) -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    leitor = argparse.ArgumentParser(description="Treina o presidente Q-learning.")
    leitor.add_argument("--guardar", action="store_true", help="substitui a tabela do jogo")
    leitor.add_argument("--figura", action="store_true", help="só desenha a curva guardada")
    leitor.add_argument("--partidas", type=int, help="treino mais curto, para mostrar ao vivo")
    leitor.add_argument("--processos", type=int, default=max(1, cpu_count() - 4))
    leitor.add_argument("--ficheiro", type=Path, default=FICHEIRO)
    escolhas = leitor.parse_args(argumentos)
    if escolhas.figura:
        _desenhar(json.loads(escolhas.ficheiro.read_text(encoding="utf-8"))["curva"])
        return
    opcoes = dict(carregar_regras()["qlearning"])
    opcoes["partidas"] = escolhas.partidas or opcoes["partidas"]
    if opcoes["partidas"] % (PONTOS * opcoes["ronda"]):
        leitor.error(f"as partidas têm de ser múltiplas de {PONTOS * opcoes['ronda']}")
    comeco = perf_counter()
    dados = _treinar(opcoes, escolhas.processos)
    _mostrar(dados)
    print(f"Tempo: {perf_counter() - comeco:.0f} s")
    if escolhas.guardar:
        texto = json.dumps(dados, ensure_ascii=False)
        # Uma linha por situação, para se poder abrir e ler.
        texto = texto.replace('"tabela": {', '"tabela": {\n').replace("]}, ", "]},\n")
        escolhas.ficheiro.write_text(texto + "\n", encoding="utf-8", newline="\n")
        print(f"Guardado em {escolhas.ficheiro}")
    elif escolhas.ficheiro.exists() and not escolhas.partidas:
        guardada = json.loads(escolhas.ficheiro.read_text(encoding="utf-8"))
        print("Tabela igual à guardada." if guardada == dados else "ATENÇÃO: tabela diferente.")


if __name__ == "__main__":
    main()
