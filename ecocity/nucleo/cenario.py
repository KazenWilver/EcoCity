"""Um começo diferente para cada semente, igual para as duas cidades."""

import random
from dataclasses import replace

from ecocity.nucleo.estado import Edificio, Estado, estado_inicial
from ecocity.nucleo.estradas import casas_novas, contar_casas_novas, procurar_estrada
from ecocity.nucleo.regras import Regras


def cenario_sorteado(regras: Regras, semente: int) -> Estado:
    """Cada cidade começa com alguns edifícios já feitos. Uma é o espelho da outra."""
    sorteio, estado = random.Random(f"cenario-{semente}"), estado_inicial(regras)
    for _ in range(regras["cenario"]["edificios"]):
        tipo = sorteio.choice(list(regras.edificios))
        casa = sorteio.choice(sorted(contar_casas_novas(estado, 0)))
        edificios, estradas = dict(estado.edificios), estado.estradas
        for jogador, onde in ((0, casa), (1, regras.mapa.espelho(casa))):
            estradas = estradas.union(casas_novas(estado, procurar_estrada(estado, jogador, onde)))
            edificios[onde] = Edificio(tipo, jogador)
        estado = replace(estado, edificios=edificios, estradas=estradas)
    return estado
