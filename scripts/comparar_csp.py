"""Mede o efeito de cada ajuda do CSP em planos de cidades aleatórias.

Uso: ``python -m scripts.comparar_csp --planos 150 --distancia 3``
"""

import argparse
import random
import sys
from dataclasses import replace
from math import isnan, nan
from statistics import mean, median
from time import perf_counter

from ecocity.agentes.aleatorio import Aleatorio
from ecocity.csp.conflitos import conflitos_minimos
from ecocity.csp.plano_urbano import montar
from ecocity.csp.problema import Problema
from ecocity.csp.resolvedor import resolver
from ecocity.nucleo.estado import Estado
from ecocity.nucleo.partida import jogar
from ecocity.nucleo.regras import Regras, carregar_regras
from scripts.arbitro_csp import resolver_com_ortools

AJUDAS = {
    "simples": (),
    "+ MRV": ("mrv",),
    "+ FC": ("forward_checking",),
    "+ AC-3": ("ac3",),
    "MRV + FC": ("mrv", "forward_checking"),
    "todas": ("mrv", "forward_checking", "ac3"),
}
MAX_NOS = 20_000
MAX_PASSOS = 200
EDIFICIOS = 4

Caso = tuple[Estado, list[str], Problema]


def casos_de_plano(regras: Regras, planos: int, semente: int) -> list[Caso]:
    """Quatro edifícios ao acaso, num momento ao acaso de uma partida."""
    acaso, casos = random.Random(semente), []
    for i in range(planos):
        presidentes = (Aleatorio(f"{semente}-{i}-a"), Aleatorio(f"{semente}-{i}-b"))
        estado = acaso.choice([e for e in jogar(regras, presidentes) if not e.resultado])
        # Saldo sorteado: com o das partidas ao acaso quase nada seria possível.
        cidades = tuple(replace(c, saldo=acaso.randint(200, 800)) for c in estado.cidades)
        estado = replace(estado, cidades=cidades)
        tipos = acaso.choices(list(regras.edificios), k=EDIFICIOS)
        casos.append((estado, tipos, montar(estado, 0, tipos).problema))
    return casos


def _linha(nome: str, nos: list, retrocessos: list, tempos: list, certos: int) -> str:
    medias = [f"{'—' if isnan(v) else format(v, '.1f'):>12}" for v in (*nos, *retrocessos)]
    return f"{nome:18}{''.join(medias)} {median(tempos):11.2f} {certos:5}/{len(tempos)}"


def _comparar(titulo: str, casos: list[Caso], possivel: bool, semente: int) -> None:
    print(f"\n{titulo}: {len(casos)} planos")
    print(
        f"{'':18}{'nós (média)':>12}{'mediana':>12}{'retrocessos':>12} {'mediana ms':>11}  certos"
    )
    for nome, ligadas in AJUDAS.items():
        ajudas = {a: a in ligadas for a in ("mrv", "forward_checking", "ac3")}
        respostas = [resolver(p, **ajudas, max_nos=MAX_NOS) for _, _, p in casos]
        certos = sum(not r.desistiu and (r.solucao is not None) == possivel for r in respostas)
        nos = [r.nos for r in respostas]
        voltas = [mean(r.retrocessos for r in respostas)]
        tempos = [r.tempo_ms for r in respostas]
        print(_linha(nome, [mean(nos), median(nos)], voltas, tempos, certos))

    locais = [
        conflitos_minimos(p, random.Random(f"{semente}-{i}"), MAX_PASSOS)
        for i, (_, _, p) in enumerate(casos)
    ]
    # Sem solução, os conflitos mínimos nunca dão uma resposta certa: só se cansam.
    certos = sum(r.solucao is not None for r in locais)
    passos = [r.passos for r in locais]
    tempos = [r.tempo_ms for r in locais]
    print(_linha("conflitos mínimos*", [mean(passos), median(passos)], [nan], tempos, certos))


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    leitor = argparse.ArgumentParser(description="Compara as técnicas de CSP.")
    leitor.add_argument("--planos", type=int, default=150)
    leitor.add_argument("--semente", type=int, default=1)
    leitor.add_argument("--distancia", type=int, default=3, help="aos poluentes; mais é apertar")
    opcoes = leitor.parse_args()

    dados = carregar_regras().dados
    csp = dados["csp"] | {"distancia_poluentes": opcoes.distancia}
    casos = casos_de_plano(Regras(dados | {"csp": csp}), opcoes.planos, opcoes.semente)
    com, sem, tempos = [], [], []
    for caso in casos:
        comeco = perf_counter()
        solucao = resolver_com_ortools(caso[0], 0, caso[1], opcoes.distancia)
        tempos.append(1000 * (perf_counter() - comeco))
        (com if solucao else sem).append(caso)

    print(f"{opcoes.planos} planos de {EDIFICIOS} edifícios, semente {opcoes.semente},", end=" ")
    print(f"poluentes a {opcoes.distancia} casas")
    print(f"Árbitro OR-Tools: {len(com)} com solução; mediana {median(tempos):.0f} ms")
    print("(o tempo do OR-Tools inclui construir o modelo)")
    _comparar("Com solução", com, True, opcoes.semente)
    _comparar("Sem solução", sem, False, opcoes.semente)
    print(f"\n* Em vez de nós, valores mudados. Pára ao fim de {MAX_PASSOS}.")
    print(f"Os outros desistem ao fim de {MAX_NOS} nós, e isso não conta como certo.")


if __name__ == "__main__":
    main()
