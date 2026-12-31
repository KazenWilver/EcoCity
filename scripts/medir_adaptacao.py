"""Mede se o jogo se adapta: as três forças, um jogador fraco e um forte, e a previsão.

Uso: ``python -m scripts.medir_adaptacao pessoa --sementes 8``. Sem partes, mede as três.
"""

import argparse
import sys
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass, replace
from functools import cache
from multiprocessing import Pool, cpu_count
from statistics import mean

from ecocity.agentes.candidatas import imaginar
from ecocity.agentes.estilos import EQUILIBRADO, FAMILIAS
from ecocity.agentes.presidentes import AGENTES, criar
from ecocity.agentes.registo import Agente
from ecocity.aprendizagem.acompanhamento import Acompanhamento
from ecocity.aprendizagem.desafio import ler_forcas
from ecocity.aprendizagem.modelo import carregar_modelo
from ecocity.logica.conhecimento import carregar_base
from ecocity.nucleo.accoes import Construir, aplicar_accao
from ecocity.nucleo.cenario import cenario_sorteado
from ecocity.nucleo.estado import estado_inicial
from ecocity.nucleo.indicadores import ids
from ecocity.nucleo.regras import carregar_regras

FRACO, MEDIO, FORTE = "Fraco", "Médio", "Forte"
ADVERSARIOS = ("reactivo", "utilidade")  # agentes que jogam sempre igual
PESSOAS = (FRACO, MEDIO, FORTE)
COM_FAVORITOS = ("industrialista", "ecologista", "social")
PARTES = FORCAS, PESSOA, PREVISAO = "forcas", "pessoa", "previsao"


@cache
def _jogo():
    regras = carregar_regras()
    return regras, carregar_base(regras), carregar_modelo()


def criar_pessoa(quem: str, semente: int) -> Agente:
    """O fraco joga 70 % das vezes ao acaso, e o médio 20 %. O forte procura o maior IDS."""
    _, base, _ = _jogo()
    familia, estilo, ruido = {
        FRACO: ("gosto", COM_FAVORITOS[semente % 3], 0.7),
        MEDIO: ("gosto", COM_FAVORITOS[semente % 3], 0.2),
        FORTE: ("objectivo", EQUILIBRADO, 0.0),
    }[quem]
    pessoa = FAMILIAS[familia](estilo, base, f"{quem}-{semente}")
    pessoa.ruido = ruido
    return pessoa


@dataclass(frozen=True)
class Partida:
    chave: tuple
    venceu: bool  # a pessoa simulada
    margem: float  # IDS da pessoa menos o do rival
    desafio: float = 0.0
    forca: str = ""
    missoes: tuple[tuple[str, int, bool], ...] = ()  # área, alvo e se foi cumprida


def jogar(tarefa: tuple[str, str, object, int]) -> Partida:
    """O adversário do Minimax é a cidade 1. As pessoas começam com o mapa vazio."""
    parte, quem, opcao, semente = tarefa
    regras, base, modelo = _jogo()
    adapta = parte == PESSOA and opcao
    pessoa = criar(quem, base, semente) if parte == FORCAS else criar_pessoa(quem, semente)
    rival = criar("minimax", base, semente, modelo=modelo if adapta else None)
    segue = Acompanhamento(regras, base, 0, modelo, adapta=bool(adapta))
    if parte == FORCAS:
        rival.forca = next(n for n in ler_forcas(regras) if n.id == opcao)

    estado = estado_inicial(regras) if parte == PESSOA else cenario_sorteado(regras, semente)
    while estado.resultado is None:
        if adapta:
            rival.forca = segue.desafio.forca
        accao = (rival if estado.jogador else pessoa).escolher(estado)
        depois = aplicar_accao(estado, accao)
        segue.observar(estado, accao, depois)
        rival.observar(estado, accao, depois)
        estado = depois
    return Partida(
        (parte, quem, opcao),
        estado.resultado.vencedor == 0,
        ids(estado, 0) - ids(estado, 1),
        segue.desafio.valor,
        segue.desafio.forca.nome,
        tuple((m.area, m.alvo, cumprida) for m, cumprida in segue.acabadas),
    )


def prever(tarefa: tuple[str, str, int]) -> tuple[int, int, int]:
    """Construções da pessoa que o rival tinha imaginado, com e sem o estilo, e o total."""
    familia, estilo, semente = tarefa
    regras, base, modelo = _jogo()
    presidentes = (
        FAMILIAS[familia](estilo, base, f"previsao-{semente}"),
        criar("reactivo", base, semente),
    )
    segue, estado = Acompanhamento(regras, base, 0, modelo), cenario_sorteado(regras, semente)
    com = sem = total = 0
    while estado.resultado is None:
        accao = presidentes[estado.jogador].escolher(estado)
        previsto = segue.previsto
        certo = previsto and previsto.confianca >= regras["estilo"]["confianca"]
        if estado.jogador == 0 and certo and isinstance(accao, Construir):
            favoritos = regras["estilos"][previsto.estilo]["favoritos"]
            tipos = [
                {getattr(c, "tipo", None) for c in imaginar(replace(estado), base, esperados)}
                for esperados in (favoritos, ())
            ]
            com, sem, total = (
                com + (accao.tipo in tipos[0]),
                sem + (accao.tipo in tipos[1]),
                total + 1,
            )
        depois = aplicar_accao(estado, accao)
        segue.observar(estado, accao, depois)
        estado = depois
    return com, sem, total


def _mostrar_previsao(contas: list[tuple[int, int, int]]) -> None:
    com, sem, total = (sum(c[i] for c in contas) for i in range(3))
    print(f"\nO rival tinha imaginado o edifício que a pessoa construiu ({total} construções):")
    print(f"  {100 * com / total:.0f} % com o estilo, {100 * sem / total:.0f} % sem ele")


def main(argumentos: Iterable[str] | None = None) -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    leitor = argparse.ArgumentParser(description="Mede a adaptação ao jogador.")
    leitor.add_argument("partes", nargs="*", help=", ".join(PARTES))
    leitor.add_argument("--sementes", type=int, default=10, help="partidas por linha")
    leitor.add_argument("--processos", type=int, default=max(1, cpu_count() - 2))
    opcoes = leitor.parse_args(argumentos)
    if estranhas := set(opcoes.partes) - set(PARTES):
        leitor.error(f"não existe {estranhas.pop()!r}. Usa: {', '.join(PARTES)}")
    partes, sementes = opcoes.partes or PARTES, range(opcoes.sementes)
    forcas = ler_forcas(_jogo()[0])
    chaves = [(FORCAS, quem, n.id) for quem in ADVERSARIOS for n in forcas]
    chaves += [(PESSOA, quem, adapta) for quem in PESSOAS for adapta in (False, True)]
    tarefas = [(*chave, s) for s in sementes for chave in chaves if chave[0] in partes]
    previsoes = [(f, e, s) for f in FAMILIAS for e in COM_FAVORITOS for s in sementes]
    with Pool(opcoes.processos) as grupo:
        partidas = grupo.map(jogar, tarefas, chunksize=1)
        contas = grupo.map(prever, previsoes, chunksize=1) if PREVISAO in partes else []

    print(f"{opcoes.sementes} partidas por linha")
    if FORCAS in partes:
        _mostrar_forcas(partidas, forcas)
    if PESSOA in partes:
        _mostrar_pessoas(partidas)
    if contas:
        _mostrar_previsao(contas)


def _ver(partidas: list[Partida], *chave) -> list[Partida]:
    return [p for p in partidas if p.chave == chave]


def _mostrar_forcas(partidas: list[Partida], forcas) -> None:
    print("\nAs três forças: o rival vence")
    for quem in ADVERSARIOS:
        for forca in forcas:
            grupo = _ver(partidas, FORCAS, quem, forca.id)
            vitorias = mean(p.margem < 0 for p in grupo)
            margem = -mean(p.margem for p in grupo)
            print(
                f"  {forca.nome:7} contra {AGENTES[quem][0]:9} "
                f"{100 * vitorias:4.0f} %   {margem:+5.1f} de IDS"
            )


def _mostrar_pessoas(partidas: list[Partida]) -> None:
    print("\nA pessoa simulada contra o Minimax")
    for quem in PESSOAS:
        for adapta in (False, True):
            grupo = _ver(partidas, PESSOA, quem, adapta)
            vitorias = mean(p.venceu for p in grupo)
            linha = f"  {quem:6} {'com' if adapta else 'sem'} adaptação: vence "
            linha += f"{100 * vitorias:3.0f} %, margem {mean(p.margem for p in grupo):+6.1f}"
            if adapta:
                finais = Counter(p.forca for p in grupo)
                linha += f"   D final {mean(p.desafio for p in grupo):.2f} {dict(finais)}"
            print(linha)
        missoes = [m for p in _ver(partidas, PESSOA, quem, True) for m in p.missoes]
        if missoes:
            areas = Counter(area for area, _, _ in missoes).most_common(3)
            print(
                f"         {len(missoes)} missões, {sum(m[2] for m in missoes)} cumpridas, "
                f"alvo médio {mean(m[1] for m in missoes):.0f}: {dict(areas)}"
            )


if __name__ == "__main__":
    main()
