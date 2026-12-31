"""Joga cada nível muitas vezes, sem janela: quantas vezes se passa, e com quem.

Uso: ``python -m scripts.medir_niveis --sementes 40``
``pessoa`` é um jogador simulado que hesita, sempre o mesmo em todos os níveis.
``minimax`` e ``utilidade`` provam que o nível se pode ganhar.
Com ``--curva``, mede o IDS normal em cada turno, para o desafio de um nível.
"""

import argparse
import sys
from collections.abc import Iterable
from dataclasses import dataclass
from functools import cache
from multiprocessing import Pool, cpu_count
from statistics import mean

from ecocity.agentes.estilos import EQUILIBRADO, FAMILIAS
from ecocity.agentes.presidentes import NOMES, criar
from ecocity.agentes.registo import Agente
from ecocity.agentes.rival import Minimax, Utilidade
from ecocity.aprendizagem.desafio import Desafio, Forca
from ecocity.csp.gerador import comecar
from ecocity.logica.conhecimento import carregar_base
from ecocity.nucleo.accoes import aplicar_accao
from ecocity.nucleo.indicadores import ids
from ecocity.nucleo.niveis import carregar_niveis
from ecocity.nucleo.regras import carregar_regras
from scripts.torneio import intervalo

PESSOA = "pessoa"
NORMAL = "normal"  # todas as famílias e estilos, à vez: dá a curva de um nível
PARCEIROS = ("parceiro", "aleatorio", "reactivo")  # quem joga a outra cidade no Salvar o Rio


@dataclass(frozen=True)
class Partida:
    chave: tuple[str, str, str]  # nível, quem joga e quem joga a outra cidade
    passou: bool
    venceu: bool
    cumpriu: bool
    ids: tuple[float, float]
    rio: float
    desafio: float
    curva: tuple[float, ...]  # o IDS de quem joga, no fim de cada turno


@cache
def _jogo():
    regras = carregar_regras()
    return regras, carregar_base(regras), carregar_niveis(regras, NOMES)


def criar_jogador(quem: str, base, estilos: list[str], semente: int) -> Agente:
    """A pessoa simulada segue os conselhos do Willfredy e hesita em 5 % a 30 % das jogadas."""
    if quem == PESSOA:
        return FAMILIAS["gosto"](EQUILIBRADO, base, f"pessoa-{semente}")
    if quem == NORMAL:
        familia = list(FAMILIAS.values())[semente // len(estilos) % len(FAMILIAS)]
        return familia(estilos[semente % len(estilos)], base, f"normal-{semente}")
    return criar(quem, base, f"{semente}-prova")


def jogar(tarefa: tuple[str, str, str, int]) -> Partida:
    id_, quem, outro, semente = tarefa
    regras, base, niveis = _jogo()
    nivel = niveis[id_]
    desafio, curva = Desafio(nivel.preparar(regras)), []
    # No nível 5, um estilo diferente em cada semente.
    estilos = list(regras["estilos"])
    estilo = estilos[semente % len(estilos)]
    estado, _ = comecar(regras, nivel, estilo, base, semente, desafio.valor)
    presidentes = (
        criar_jogador(quem, base, estilos, semente),
        criar(outro, base, f"{semente}-rival"),
    )
    rival = presidentes[1]
    if nivel.forca and isinstance(rival, Minimax | Utilidade):
        rival.forca = Forca("nivel", nivel.nome, **nivel.forca)
    while estado.resultado is None:
        if not nivel.forca and type(rival) is Minimax:
            rival.forca = desafio.forca
        turno, fecha = estado.turno, estado.jogador == 1
        estado = aplicar_accao(estado, presidentes[estado.jogador].escolher(estado))
        if fecha:
            curva.append(ids(estado, 0))
            # Como no jogo: só quem muda de força é que se compara com a pessoa.
            adapta = not nivel.forca and type(rival) is Minimax
            desafio.observar(turno, curva[-1], ids(estado, 1) if adapta else None)
    return Partida(
        (id_, quem, outro),
        nivel.passou(estado, 0),
        estado.resultado.vencedor == 0,
        nivel.cumprido(estado, 0),
        (ids(estado, 0), ids(estado, 1)),
        estado.rio,
        desafio.valor,
        tuple(curva),
    )


def main(argumentos: Iterable[str] | None = None) -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    niveis = _jogo()[2]
    leitor = argparse.ArgumentParser(description="Mede a dificuldade dos níveis.")
    leitor.add_argument("niveis", nargs="*", help=", ".join(niveis))
    leitor.add_argument("--sementes", type=int, default=20, help="partidas por linha")
    leitor.add_argument("--quem", nargs="*", default=[PESSOA, "minimax"])
    leitor.add_argument("--processos", type=int, default=max(1, cpu_count() - 2))
    leitor.add_argument("--curva", action="store_true", help="o IDS normal em cada turno")
    opcoes = leitor.parse_args(argumentos)
    if estranhos := set(opcoes.niveis) - set(niveis):
        leitor.error(f"não existe {estranhos.pop()!r}. Usa: {', '.join(niveis)}")
    if opcoes.curva:
        # Contra o Reactivo, que é rápido: quem joga do outro lado quase não muda o meu IDS.
        chaves = [(id_, NORMAL, "reactivo") for id_ in opcoes.niveis or niveis]
    else:
        chaves = [
            (id_, quem, outro)
            for id_ in opcoes.niveis or niveis
            for quem in opcoes.quem
            for outro in (PARCEIROS if niveis[id_].equipa else (niveis[id_].rival,))
        ]
    tarefas = [(*chave, s) for s in range(opcoes.sementes) for chave in chaves]
    with Pool(opcoes.processos) as grupo:
        partidas = grupo.map(jogar, tarefas, chunksize=1)
    print(f"{opcoes.sementes} partidas por linha. Entre parênteses, a margem de erro a 95 %")
    for id_, quem, outro in chaves:
        grupo = [p for p in partidas if p.chave == (id_, quem, outro)]
        passou = sum(p.passou for p in grupo)
        baixo, alto = intervalo(passou, len(grupo))
        if opcoes.curva:
            completas = (p.curva for p in grupo if len(p.curva) == niveis[id_].turnos)
            turnos = zip(*completas, strict=True)
            print(f"  {niveis[id_].nome}: {[round(mean(t)) for t in turnos]}")
            continue
        print(
            f"  {niveis[id_].nome:18} {quem:9} com {outro:9}"
            f" passa {100 * passou / len(grupo):3.0f} % ({baixo:.0f} a {alto:.0f})"
            f"   vence {100 * mean(p.venceu for p in grupo):3.0f} %"
            f"   cumpre {100 * mean(p.cumpriu for p in grupo):3.0f} %"
            f"   IDS {mean(p.ids[0] for p in grupo):.0f} contra {mean(p.ids[1] for p in grupo):.0f}"
            f"   rio {mean(p.rio for p in grupo):.0f}   D {mean(p.desafio for p in grupo):.2f}"
        )


if __name__ == "__main__":
    main()
