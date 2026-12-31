"""Partidas entre presidentes, sem janela. Cada começo joga-se duas vezes, com os lados trocados.

Uso: ``python -m scripts.torneio minimax utilidade --sementes 100``
Sem agentes, jogam todos contra todos.
"""

import argparse
import sys
from collections.abc import Iterable
from dataclasses import dataclass
from functools import cache
from itertools import combinations
from math import sqrt
from multiprocessing import Pool, cpu_count
from statistics import mean, stdev

from ecocity.agentes.presidentes import AGENTES, ANTECIPA, SEM_TREINO, criar
from ecocity.logica.conhecimento import carregar_base
from ecocity.nucleo.accoes import aplicar_accao
from ecocity.nucleo.cenario import cenario_sorteado
from ecocity.nucleo.indicadores import ids
from ecocity.nucleo.regras import carregar_regras

NOMES = {id_: nome for id_, (nome, _) in AGENTES.items()} | {
    SEM_TREINO: "Q-learning sem treino",
    ANTECIPA: "Minimax que antecipa",
}


@dataclass(frozen=True)
class Encontro:
    """Uma partida, vista pelo primeiro agente do par."""

    lado: int  # em que cidade jogou
    pontos: float  # 1 vitória, 0,5 empate, 0 derrota
    ids: tuple[float, float]  # o dele e o do adversário
    rio: float
    motivo: str
    tempos_ms: tuple[float, ...]  # das jogadas do primeiro agente


@cache
def _jogo():
    regras = carregar_regras()
    return regras, carregar_base(regras)


def jogar(tarefa: tuple[str, str, int, int]) -> Encontro:
    primeiro, segundo, semente, lado = tarefa
    antecipa = primeiro == ANTECIPA
    primeiro = "minimax" if antecipa else primeiro
    regras, base = _jogo()
    presidentes = [criar(primeiro, base, f"{semente}-a"), criar(segundo, base, f"{semente}-b")]
    if lado:
        presidentes.reverse()
    estado, tempos = cenario_sorteado(regras, semente), []
    while estado.resultado is None:
        if antecipa and estado.jogador != lado:
            presidentes[lado].ideias = presidentes[lado].antecipar(estado)
        registo = presidentes[estado.jogador].decidir(estado)
        if estado.jogador == lado:
            tempos.append(registo.tempo_ms)
        estado = aplicar_accao(estado, registo.accao)
    vencedor = estado.resultado.vencedor
    pontos = 0.5 if vencedor is None else float(vencedor == lado)
    notas = ids(estado, lado), ids(estado, 1 - lado)
    return Encontro(lado, pontos, notas, estado.rio, estado.resultado.motivo, tuple(tempos))


def intervalo(vitorias: int, partidas: int) -> tuple[float, float]:
    """Intervalo de Wilson a 95 % para a percentagem de vitórias."""
    z, p = 1.96, vitorias / partidas
    meio = p + z * z / (2 * partidas)
    folga = z * sqrt(p * (1 - p) / partidas + z * z / (4 * partidas * partidas))
    divisor = 1 + z * z / partidas
    return 100 * (meio - folga) / divisor, 100 * (meio + folga) / divisor


def _mostrar(primeiro: str, segundo: str, encontros: list[Encontro]) -> None:
    total = len(encontros)
    vitorias = sum(e.pontos == 1 for e in encontros)
    derrotas = sum(e.pontos == 0 for e in encontros)
    baixo, alto = intervalo(vitorias, total)
    margens = [e.ids[0] - e.ids[1] for e in encontros]
    tempos = [t for e in encontros for t in e.tempos_ms]
    na_primeira = sum(e.pontos == 1 for e in encontros if e.lado == 0)
    print(f"\n{NOMES[primeiro]} contra {NOMES[segundo]}: {total} partidas")
    print(
        f"  vence {100 * vitorias / total:.1f} %  (95 %: {baixo:.1f} a {alto:.1f})"
        f"   {vitorias} vitórias, {derrotas} derrotas, {total - vitorias - derrotas} empates"
    )
    print(
        f"  IDS {mean(e.ids[0] for e in encontros):.1f} contra "
        f"{mean(e.ids[1] for e in encontros):.1f}"
        f"   margem {mean(margens):+.1f} (desvio {stdev(margens):.1f})"
        f"   rio {mean(e.rio for e in encontros):.0f}"
    )
    print(
        f"  a jogar primeiro venceu {na_primeira}, a jogar depois {vitorias - na_primeira}"
        f"   tempo por jogada: média {mean(tempos):.0f} ms, máximo {max(tempos):.0f} ms",
        flush=True,
    )


def main(argumentos: Iterable[str] | None = None) -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    leitor = argparse.ArgumentParser(description="Torneio entre presidentes.")
    leitor.add_argument("agentes", nargs="*", help=", ".join(NOMES))
    leitor.add_argument("--sementes", type=int, default=10, help="cada uma dá duas partidas")
    leitor.add_argument("--primeira", type=int, default=0, help="primeira semente")
    leitor.add_argument("--processos", type=int, default=max(1, cpu_count() // 2))
    opcoes = leitor.parse_args(argumentos)
    if estranhos := set(opcoes.agentes) - set(NOMES):
        leitor.error(f"não existe {estranhos.pop()!r}. Usa: {', '.join(NOMES)}")
    if len(set(opcoes.agentes)) == 1 or opcoes.sementes < 1:
        leitor.error("são precisos dois agentes diferentes e pelo menos uma semente")
    # Do mais completo para o mais simples, para o favorito vir primeiro.
    nomes = opcoes.agentes or list(reversed(AGENTES))
    sementes = range(opcoes.primeira, opcoes.primeira + opcoes.sementes)
    with Pool(opcoes.processos) as grupo:
        for primeiro, segundo in combinations(nomes, 2):
            tarefas = [(primeiro, segundo, s, lado) for s in sementes for lado in (0, 1)]
            _mostrar(primeiro, segundo, grupo.map(jogar, tarefas, chunksize=1))


if __name__ == "__main__":
    main()
