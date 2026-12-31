"""Mede a base de conhecimento em cidades aleatórias e põe os conselhos à prova.

Uso: ``python -m scripts.medir_logica --partidas 30``
"""

import argparse
import sys
from collections import Counter
from statistics import mean, median
from time import perf_counter

from ecocity.agentes.aleatorio import Aleatorio
from ecocity.csp.plano_urbano import propor
from ecocity.logica.conhecimento import RECOMENDA, URGENTE, Base, carregar_base
from ecocity.logica.conselheira import Conselho, aconselhar
from ecocity.logica.percepcao import SERVICOS
from ecocity.nucleo.accoes import Accao, Construir, Poupar, accoes_legais
from ecocity.nucleo.estado import Estado
from ecocity.nucleo.indicadores import ids
from ecocity.nucleo.mapa import Casa, distancia
from ecocity.nucleo.partida import Presidente, jogar
from ecocity.nucleo.regras import Regras, carregar_regras


class SegueKianda:
    """Faz sempre o primeiro conselho que consegue. Só serve para avaliar as regras."""

    def __init__(self, base: Base):
        self.base = base

    def escolher(self, estado: Estado) -> Accao:
        legais: dict[str, set[Casa]] = {}
        for accao in accoes_legais(estado):
            if isinstance(accao, Construir):
                legais.setdefault(accao.tipo, set()).add(accao.casa)
        for conselho in aconselhar(estado, estado.jogador, self.base).conselhos:
            if conselho.grau in (URGENTE, RECOMENDA) and conselho.tipo in legais:
                return self._colocar(estado, conselho, legais[conselho.tipo])
        return Poupar()

    def _colocar(self, estado: Estado, conselho: Conselho, casas: set[Casa]) -> Construir:
        """Onde serve mais habitações do conselho; se empatar, onde o CSP gasta menos rua."""
        tipo, regras = conselho.tipo, estado.regras
        plano = propor(estado, estado.jogador, [tipo]).plano
        permitidas = casas & set(plano.problema.dominios[0]) or casas
        alvos = [f.termos[1] for f in conselho.factos if isinstance(f.termos[1], tuple)]
        alcance = regras["distancias"].get(SERVICOS.get(tipo), 0)

        def ordem(casa: Casa) -> tuple:
            servidas = sum(distancia(casa, h) <= alcance for h in alvos)
            return -servidas, len(plano.ruas[casa]), regras.mapa.ordem(casa)

        return Construir(tipo, min(permitidas, key=ordem))


def _medir_motor(regras: Regras, base: Base, partidas: int, semente: int) -> None:
    usadas, factos, conclusoes, voltas, alturas, tempos = Counter(), [], [], [], [], []
    for i in range(partidas):
        presidentes = (Aleatorio(f"{semente}-{i}-a"), Aleatorio(f"{semente}-{i}-b"))
        for estado in jogar(regras, presidentes):
            comeco = perf_counter()
            parecer = aconselhar(estado, estado.jogador, base)
            tempos.append(1000 * (perf_counter() - comeco))
            usadas.update(parecer.saber.regras_usadas)
            factos.append(len(parecer.percebidos))
            conclusoes.append(len(parecer.saber.conclusoes))
            voltas.append(max(parecer.saber.voltas.values()))
            alturas += [parecer.porque(f).altura for c in parecer.conselhos for f in c.factos]
    print(f"{len(tempos)} cidades de {partidas} partidas ao acaso, {len(base.regras)} regras")
    for nome, valores in (("factos percebidos", factos), ("conclusões", conclusoes)):
        print(f"{nome:20} média {mean(valores):5.1f}   máximo {max(valores)}")
    print(f"{'voltas com factos':20} média {mean(voltas):5.1f}   máximo {max(voltas)}")
    print(f"{'tempo (ms)':20} mediana {median(tempos):.1f}   máximo {max(tempos):.1f}")
    print("altura das explicações:", dict(sorted(Counter(alturas).items())))
    print("\nCidades em que cada regra dispara:")
    for regra in base.regras:
        print(f"  {regra.id:4} {100 * usadas[regra.id] / len(tempos):5.1f} %  {regra}")


def _por_a_prova(regras: Regras, base: Base, partidas: int, semente: int) -> None:
    """O mesmo adversário, com e sem os conselhos. Os lados trocam a cada partida."""
    print(f"\n{partidas} partidas contra o Aleatório, com os lados trocados:")
    for nome in ("Segue a Kianda", "Aleatório"):
        notas, dele, vitorias, rios = [], [], 0, []
        for i in range(partidas):
            lado = i % 2
            eu: Presidente = SegueKianda(base) if nome != "Aleatório" else Aleatorio(f"{i}-eu")
            outro = Aleatorio(f"{semente}-{i}-outro")
            *_, fim = jogar(regras, (eu, outro) if lado == 0 else (outro, eu))
            notas.append(ids(fim, lado))
            dele.append(ids(fim, 1 - lado))
            vitorias += fim.resultado.vencedor == lado
            rios.append(fim.rio)
        print(
            f"  {nome:16} IDS {mean(notas):5.1f}   adversário {mean(dele):5.1f}"
            f"   vitórias {vitorias}/{partidas}   rio {mean(rios):5.1f}"
        )


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    leitor = argparse.ArgumentParser(description="Mede as regras da Kianda.")
    leitor.add_argument("--partidas", type=int, default=30)
    leitor.add_argument("--semente", type=int, default=1)
    opcoes = leitor.parse_args()
    regras = carregar_regras()
    base = carregar_base(regras)
    _medir_motor(regras, base, opcoes.partidas, opcoes.semente)
    _por_a_prova(regras, base, opcoes.partidas, opcoes.semente)


if __name__ == "__main__":
    main()
