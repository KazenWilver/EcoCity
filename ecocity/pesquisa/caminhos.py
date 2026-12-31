"""Pesquisa de caminhos. Uma só função; cada algoritmo é uma forma de ordenar a fronteira."""

import heapq
from collections.abc import Callable, Hashable, Iterable
from dataclasses import dataclass, field
from itertools import count
from math import inf
from time import perf_counter

# Prioridade de um nó na fronteira: sai primeiro o que tiver o menor valor.
# ``n`` é a ordem de chegada e ``g`` o custo desde o início.
PRIORIDADES: dict[str, Callable] = {
    "bfs": lambda n, g: n,  # o mais antigo: fila (FIFO)
    "dfs": lambda n, g: -n,  # o mais recente: pilha (LIFO)
    "ucs": lambda n, g: g,  # o mais barato até agora
}


@dataclass(frozen=True)
class Pesquisa:
    """O que a pesquisa encontrou e o trabalho que teve."""

    caminho: tuple | None  # do início ao objectivo; ``None`` se não houver solução
    custo: float
    explorados: tuple  # nós expandidos, por ordem
    anterior: dict = field(repr=False)  # de onde se chegou a cada nó expandido
    tempo_ms: float = field(compare=False)


def _reconstruir(anterior: dict, no: Hashable) -> tuple:
    caminho = []
    while no is not None:
        caminho.append(no)
        no = anterior[no]
    return tuple(reversed(caminho))


def procurar(
    inicio: Hashable,
    objectivo: Callable[[Hashable], bool],
    vizinhos: Callable[[Hashable], Iterable[tuple[Hashable, float]]],
    algoritmo: str,
) -> Pesquisa:
    """Procura um caminho em grafo: cada nó expande-se uma vez no máximo.

    ``vizinhos(no)`` devolve pares ``(vizinho, custo do passo)``.
    """
    comeco = perf_counter()
    prioridade = PRIORIDADES[algoritmo]
    chegada = count()
    fronteira = [(0, next(chegada), inicio, None, 0)]
    anterior: dict = {}
    caminho, custo = None, inf

    while fronteira:
        _, _, no, pai, g = heapq.heappop(fronteira)
        if no in anterior:  # já se expandiu por um caminho que saiu antes
            continue
        anterior[no] = pai
        if objectivo(no):  # testa-se ao expandir, não ao gerar
            caminho, custo = _reconstruir(anterior, no), g
            break
        passos = list(vizinhos(no))
        if algoritmo == "dfs":  # na pilha, o último a entrar é o primeiro a sair
            passos.reverse()
        for vizinho, passo in passos:
            if vizinho not in anterior:
                n, novo_g = next(chegada), g + passo
                heapq.heappush(fronteira, (prioridade(n, novo_g), n, vizinho, no, novo_g))

    return Pesquisa(caminho, custo, tuple(anterior), anterior, 1000 * (perf_counter() - comeco))
