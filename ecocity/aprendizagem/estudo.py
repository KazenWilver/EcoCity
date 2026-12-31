"""Partidas de pessoas com uma carta secreta. A carta é a etiqueta verdadeira do estilo.

Só guarda o que a pessoa aceitou: a carta, as jogadas e os números do modelo.
"""

import json
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from random import Random
from uuid import uuid4

from ecocity.aprendizagem.historico import ENTRADAS, Historico
from ecocity.configuracao import RAIZ
from ecocity.logica.conhecimento import Base
from ecocity.nucleo.accoes import Accao, Construir, Demolir, Melhorar
from ecocity.nucleo.estado import Estado
from ecocity.nucleo.regras import Regras

PASTA = RAIZ / "partidas"
VERSAO = 1
ADVERSARIO = "reactivo"  # o mesmo das partidas de treino


@dataclass(frozen=True)
class PartidaDePessoa:
    carta: str
    exemplos: dict[int, tuple[float, ...]]  # por turno, os valores de ``ENTRADAS``


def ler_partidas(pasta: Path = PASTA) -> list[PartidaDePessoa]:
    """Salta os ficheiros estragados e os de entradas antigas."""
    partidas = []
    for ficheiro in sorted(pasta.glob("*.json")):
        try:
            dados = json.loads(ficheiro.read_text(encoding="utf-8"))
            if dados["versao"] != VERSAO or dados["entradas"] != list(ENTRADAS):
                continue
            exemplos = {int(t): tuple(map(float, v)) for t, v in dados["exemplos"].items()}
            if all(len(v) == len(ENTRADAS) for v in exemplos.values()):
                partidas.append(PartidaDePessoa(str(dados["carta"]), exemplos))
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            continue
    return partidas


def tirar_carta(regras: Regras, acaso: Random, pasta: Path | None) -> str:
    """Um dos estilos com menos partidas, para ficarem todos com quantidades parecidas."""
    feitas = Counter(p.carta for p in ler_partidas(pasta)) if pasta else Counter()
    menos = min(feitas[e] for e in regras["estilos"])
    return acaso.choice([e for e in regras["estilos"] if feitas[e] == menos])


def _escrever(accao: Accao) -> list:
    match accao:
        case Construir(tipo, casa):
            return ["construir", tipo, *casa]
        case Melhorar(casa):
            return ["melhorar", *casa]
        case Demolir(casa):
            return ["demolir", *casa]
        case _:
            return ["poupar"]


class Estudo:
    """Grava uma partida em memória. Só vai para o disco se a partida chegar ao fim."""

    def __init__(self, carta: str, base: Base, jogador: int):
        self.carta = carta
        self.guardada = False
        self._historico = Historico(jogador, base)
        self._jogadas: list[list] = []
        self._exemplos: dict[int, list[float]] = {}

    def observar(self, antes: Estado, accao: Accao, depois: Estado) -> None:
        self._historico.observar(antes, accao, depois)
        self._jogadas.append([antes.jogador, *_escrever(accao)])
        turno = self._historico.turnos
        if antes.jogador == 1 and turno in depois.regras["estilo"]["registos"]:
            self._exemplos[turno] = [round(v, 4) for v in self._historico.entradas]

    def guardar(self, pasta: Path) -> bool:
        """O nome do ficheiro é sorteado, para não dizer nada sobre a pessoa."""
        dados = {
            "versao": VERSAO,
            "carta": self.carta,
            "entradas": list(ENTRADAS),
            "exemplos": self._exemplos,
            "jogadas": self._jogadas,
        }
        try:
            pasta.mkdir(exist_ok=True)
            texto = json.dumps(dados, ensure_ascii=False)
            (pasta / f"{uuid4().hex}.json").write_text(texto, encoding="utf-8")
        except OSError:
            return False
        self.guardada = True
        return True
