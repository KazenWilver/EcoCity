"""Joga partidas entre jogadores simulados e guarda exemplos com o estilo verdadeiro."""

import csv
import random
from collections.abc import Iterable
from dataclasses import astuple, dataclass
from pathlib import Path

from ecocity.agentes.estilos import FAMILIAS
from ecocity.agentes.presidentes import criar
from ecocity.aprendizagem.historico import ENTRADAS, Historico
from ecocity.configuracao import RAIZ
from ecocity.logica.conhecimento import Base
from ecocity.nucleo.accoes import aplicar_accao
from ecocity.nucleo.cenario import cenario_sorteado
from ecocity.nucleo.estado import estado_inicial
from ecocity.nucleo.indicadores import ids
from ecocity.nucleo.regras import Regras

FICHEIRO = RAIZ / "dados" / "estilos.csv"

TREINO, VALIDACAO, TESTE, TESTE_NOVO = "treino", "validacao", "teste", "teste_novo"
CONHECIDAS, NOVA = ("gosto", "meta", "alarme"), "objectivo"
# O número de uma partida é a sua semente e diz a que conjunto pertence.
NUMEROS = {
    TREINO: range(20000, 22736),
    VALIDACAO: range(23000, 23456),
    TESTE: range(28000, 28456),
    TESTE_NOVO: range(29000, 29480),
}
# Contra o Aleatório, que vai à falência, muitas partidas acabavam antes do turno 10.
ADVERSARIO = "reactivo"


@dataclass(frozen=True)
class Exemplo:
    """Uma linha do conjunto de dados: uma cidade a meio de uma partida."""

    partida: int
    conjunto: str
    familia: str
    estilo: str
    turno: int
    entradas: tuple[float, ...]


def classificar_partida(numero: int, estilos: list[str]) -> tuple[str, str, str]:
    """Conjunto, família e estilo da partida. Os estilos e as famílias vão rodando."""
    conjunto = next(nome for nome, numeros in NUMEROS.items() if numero in numeros)
    familia = CONHECIDAS[numero // len(estilos) % len(CONHECIDAS)]
    if conjunto == TESTE_NOVO:
        familia = NOVA
    return conjunto, familia, estilos[numero % len(estilos)]


def sortear_comeco(numero: int) -> tuple[int, bool]:
    """Em que cidade joga e se o mapa começa vazio.

    Contra uma pessoa começa vazio; na demonstração, com alguns edifícios.
    """
    acaso = random.Random(f"partida-{numero}")
    return acaso.randrange(2), acaso.random() < 0.5


def jogar_partida(regras: Regras, base: Base, numero: int) -> tuple[list[Exemplo], list[float]]:
    """Os exemplos de uma partida e, à parte, o IDS do jogador em cada turno."""
    conjunto, familia, estilo = classificar_partida(numero, list(regras["estilos"]))
    lado, vazio = sortear_comeco(numero)
    presidentes = [
        FAMILIAS[familia](estilo, base, f"estilo-{numero}"),
        criar(ADVERSARIO, base, numero),
    ]
    if lado:
        presidentes.reverse()
    estado = estado_inicial(regras) if vazio else cenario_sorteado(regras, numero)

    historico, exemplos, notas = Historico(lado, base), [], []
    while estado.resultado is None:
        accao = presidentes[estado.jogador].escolher(estado)
        depois = aplicar_accao(estado, accao)
        historico.observar(estado, accao, depois)
        if estado.jogador == 1:
            notas.append(ids(depois, lado))
            if historico.turnos in regras["estilo"]["registos"]:
                entradas = tuple(round(v, 4) for v in historico.entradas)
                exemplos.append(
                    Exemplo(numero, conjunto, familia, estilo, historico.turnos, entradas)
                )
        estado = depois
    return exemplos, notas


def guardar(exemplos: Iterable[Exemplo], ficheiro: Path = FICHEIRO) -> None:
    ficheiro.parent.mkdir(exist_ok=True)
    with ficheiro.open("w", encoding="utf-8", newline="") as saida:
        folha = csv.writer(saida, lineterminator="\n")
        folha.writerow(["partida", "conjunto", "familia", "estilo", "turno", *ENTRADAS])
        for exemplo in exemplos:
            *resto, entradas = astuple(exemplo)
            folha.writerow([*resto, *(f"{v:g}" for v in entradas)])


def ler(ficheiro: Path = FICHEIRO) -> list[Exemplo]:
    with ficheiro.open(encoding="utf-8", newline="") as entrada:
        return [
            Exemplo(
                int(linha["partida"]),
                linha["conjunto"],
                linha["familia"],
                linha["estilo"],
                int(linha["turno"]),
                tuple(float(linha[nome]) for nome in ENTRADAS),
            )
            for linha in csv.DictReader(entrada)
        ]
