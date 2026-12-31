"""Mede o equilíbrio do jogo entre dois agentes iguais: quem joga primeiro e o que se constrói.

Uso: ``python -m scripts.calibrar utilidade --sementes 200``
"""

import argparse
import sys
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass
from functools import cache
from multiprocessing import Pool, cpu_count
from statistics import mean

from ecocity.agentes.presidentes import AGENTES, criar
from ecocity.logica.conhecimento import carregar_base
from ecocity.nucleo.accoes import Construir, Melhorar, aplicar_accao
from ecocity.nucleo.cenario import cenario_sorteado
from ecocity.nucleo.indicadores import ids
from ecocity.nucleo.regras import carregar_regras
from scripts.torneio import intervalo

MAX_DE_UM_EDIFICIO = 40  # % das construções de quem vence
MIN_DE_UM_EDIFICIO = 2  # % das construções de quem vence
MIN_COM_INDUSTRIA = 25  # % das cidades que vencem
MAX_DE_QUEM_COMECA = 55  # % das partidas com vencedor


@dataclass(frozen=True)
class Partida:
    vencedor: int | None
    construidos: tuple[Counter, Counter]
    melhorados: tuple[Counter, Counter]
    saldos: tuple[int, int]
    ids: tuple[float, float]
    rio: float


@cache
def _jogo():
    regras = carregar_regras()
    return regras, carregar_base(regras)


def jogar(tarefa: tuple[str, int]) -> Partida:
    agente, semente = tarefa
    regras, base = _jogo()
    presidentes = [criar(agente, base, f"{semente}-{lado}") for lado in "ab"]
    estado, construidos = cenario_sorteado(regras, semente), (Counter(), Counter())
    melhorados = Counter(), Counter()
    while estado.resultado is None:
        accao = presidentes[estado.jogador].escolher(estado)
        if isinstance(accao, Construir):
            construidos[estado.jogador][accao.tipo] += 1
        elif isinstance(accao, Melhorar):
            melhorados[estado.jogador][estado.edificios[accao.casa].tipo] += 1
        estado = aplicar_accao(estado, accao)
    return Partida(
        estado.resultado.vencedor,
        construidos,
        melhorados,
        tuple(c.saldo for c in estado.cidades),
        tuple(ids(estado, j) for j in (0, 1)),
        estado.rio,
    )


def main(argumentos: Iterable[str] | None = None) -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    leitor = argparse.ArgumentParser(description="Mede o equilíbrio do jogo.")
    leitor.add_argument("agente", nargs="?", default="utilidade", choices=AGENTES)
    leitor.add_argument("--sementes", type=int, default=200, help="uma partida cada")
    leitor.add_argument("--processos", type=int, default=max(1, cpu_count() - 2))
    opcoes = leitor.parse_args(argumentos)
    catalogo = _jogo()[0].edificios
    with Pool(opcoes.processos) as grupo:
        tarefas = [(opcoes.agente, s) for s in range(opcoes.sementes)]
        partidas = grupo.map(jogar, tarefas, chunksize=1)

    decididas = [p for p in partidas if p.vencedor is not None]
    print(f"{AGENTES[opcoes.agente][0]} contra si próprio: {len(partidas)} partidas")
    if not decididas:
        print("  nenhuma teve vencedor")
        return
    primeiro = sum(p.vencedor == 0 for p in decididas)
    parte = 100 * primeiro / len(decididas)
    baixo, alto = intervalo(primeiro, len(decididas))
    print(
        f"  quem joga primeiro vence {primeiro} de {len(decididas)}: {parte:.1f} % "
        f"(95 %: {baixo:.1f} a {alto:.1f}), {len(partidas) - len(decididas)} empates"
        f"   meta: até {MAX_DE_QUEM_COMECA} %"
    )
    print(
        f"  no fim: IDS {mean(n for p in partidas for n in p.ids):.1f}, "
        f"{mean(s for p in partidas for s in p.saldos):.0f} moedas por gastar, "
        f"rio {mean(p.rio for p in partidas):.0f}"
    )
    soma = sum((p.construidos[p.vencedor] for p in decididas), Counter())
    melhores = sum((p.melhorados[p.vencedor] for p in decididas), Counter())
    com_industria = sum(p.construidos[p.vencedor]["industria"] > 0 for p in decididas)
    print(
        f"  cidades vencedoras que constroem indústria: "
        f"{100 * com_industria / len(decididas):.0f} %   meta: {MIN_COM_INDUSTRIA} % ou mais"
    )
    print(
        f"  o que constroem os vencedores (meta: {MIN_DE_UM_EDIFICIO} a {MAX_DE_UM_EDIFICIO} % "
        "cada) e o que melhoram:"
    )
    for tipo in sorted(catalogo, key=lambda t: -soma[t]):
        nome = catalogo[tipo].nome
        print(
            f"    {nome:22} {100 * soma[tipo] / soma.total():5.1f} %"
            f"   {100 * melhores[tipo] / max(1, melhores.total()):5.1f} %"
        )
    print(
        f"  por vencedor: {soma.total() / len(decididas):.1f} construções e "
        f"{melhores.total() / len(decididas):.1f} melhorias"
    )


if __name__ == "__main__":
    main()
