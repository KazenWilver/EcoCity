"""Compara o Minimax com e sem cortes alfa-beta nas mesmas cidades.

Uso: ``python -m scripts.medir_minimax --cidades 200``
"""

import argparse
import sys
from dataclasses import replace
from multiprocessing import Pool, cpu_count
from statistics import mean

from ecocity.agentes.presidentes import criar
from ecocity.logica.conhecimento import carregar_base
from ecocity.nucleo.accoes import aplicar_accao
from ecocity.nucleo.cenario import cenario_sorteado
from ecocity.nucleo.estado import Estado
from ecocity.nucleo.regras import Regras, carregar_regras


def _cidade(regras: Regras, numero: int) -> Estado:
    """Uma cidade a meio de uma partida. O número decide o começo e a fase."""
    base = carregar_base(regras)
    presidentes = criar("reactivo", base, 0), criar("utilidade", base, 0)
    estado = cenario_sorteado(regras, numero)
    for _ in range(numero % (2 * regras.turnos - 2)):
        novo = aplicar_accao(estado, presidentes[estado.jogador].escolher(estado))
        if novo.resultado:
            break
        estado = novo
    return estado


def comparar(tarefa: tuple[int, int]) -> dict[bool, tuple[float, int, float]]:
    """Valor, nós e tempo, com e sem cortes. Conta só o Minimax."""
    numero, profundidade = tarefa
    regras = carregar_regras()
    estado, medidas = _cidade(regras, numero), {}
    for cortes in (True, False):
        opcoes = regras["minimax"] | {
            "profundidade": profundidade,
            "cortes_alfa_beta": cortes,
            "max_nos_minimax": 1_000_000,
        }
        com_opcoes = replace(estado, regras=Regras(regras.dados | {"minimax": opcoes}))
        analise = criar("minimax", carregar_base(regras), 0).decidir(com_opcoes).analise
        medidas[cortes] = analise.melhor.valor, analise.nos, analise.tempo_ms
    return medidas


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    leitor = argparse.ArgumentParser(description="Mede os cortes alfa-beta.")
    leitor.add_argument("--cidades", type=int, default=40)
    leitor.add_argument("--processos", type=int, default=max(1, cpu_count() // 2))
    opcoes = leitor.parse_args()
    print(f"{opcoes.cidades} cidades   (nós e tempo são médias por jogada)")
    print("jogadas   nós sem   nós com   poupa   ms sem   ms com   mesmo valor")
    with Pool(opcoes.processos) as grupo:
        for profundidade in (1, 2, 3):
            tarefas = [(n, profundidade) for n in range(opcoes.cidades)]
            medidas = grupo.map(comparar, tarefas, chunksize=1)
            iguais = sum(m[True][0] == m[False][0] for m in medidas)
            nos = {c: mean(m[c][1] for m in medidas) for c in (True, False)}
            ms = {c: mean(m[c][2] for m in medidas) for c in (True, False)}
            print(
                f"{profundidade:7} {nos[False]:9.0f} {nos[True]:9.0f}"
                f" {100 * (1 - nos[True] / nos[False]):6.0f} %"
                f" {ms[False]:8.0f} {ms[True]:8.0f}   {iguais} de {opcoes.cidades}",
                flush=True,
            )


if __name__ == "__main__":
    main()
