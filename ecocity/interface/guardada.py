"""A partida a meio: guarda-se a receita (nível, semente e jogadas), e não a cidade."""

import json
from dataclasses import asdict, dataclass
from pathlib import Path

from ecocity.interface.livre import JogoLivre
from ecocity.nucleo.accoes import Accao, Construir, Demolir, Melhorar, Poupar

VERSAO = 3  # muda com as regras: uma partida antiga já não se podia repetir


@dataclass(frozen=True)
class Guardada:
    semente: int
    rival: str
    nivel: str | None  # ``None`` no jogo livre
    estilo: str  # o do mundo do nível 5
    desafio: float  # o do começo da partida, que decidiu os eventos
    accoes: tuple[Accao, ...]
    livre: JogoLivre = JogoLivre()  # as escolhas do jogo livre
    com_ajuda: bool = False  # se já abriu o conselheiro


def _escrever(accao: Accao) -> list:
    match accao:
        case Construir(tipo, (x, y)):
            return ["construir", tipo, x, y]
        case Melhorar((x, y)):
            return ["melhorar", x, y]
        case Demolir((x, y)):
            return ["demolir", x, y]
        case _:
            return ["poupar"]


def _ler(dados: list) -> Accao:
    match dados:
        case ["construir", str(tipo), int(x), int(y)]:
            return Construir(tipo, (x, y))
        case ["melhorar", int(x), int(y)]:
            return Melhorar((x, y))
        case ["demolir", int(x), int(y)]:
            return Demolir((x, y))
        case ["poupar"]:
            return Poupar()
    raise ValueError(f"jogada desconhecida: {dados}")


def guardar(partida: Guardada, ficheiro: Path) -> bool:
    """Escreve ao lado e só depois troca: uma falha de luz não estraga o que já havia."""
    dados = {
        "versao": VERSAO,
        "semente": partida.semente,
        "rival": partida.rival,
        "nivel": partida.nivel,
        "estilo": partida.estilo,
        "desafio": partida.desafio,
        "livre": asdict(partida.livre),
        "com_ajuda": partida.com_ajuda,
        "jogadas": [_escrever(a) for a in partida.accoes],
    }
    ao_lado = ficheiro.with_suffix(".novo")
    try:
        ficheiro.parent.mkdir(exist_ok=True)
        ao_lado.write_text(json.dumps(dados) + "\n", encoding="utf-8")
        ao_lado.replace(ficheiro)
    except OSError:
        return False
    return True


def ler(ficheiro: Path) -> Guardada | None:
    """``None`` se não houver partida, ou se o ficheiro estiver estragado."""
    try:
        dados = json.loads(ficheiro.read_text(encoding="utf-8"))
        semente, rival, nivel = dados["semente"], dados["rival"], dados["nivel"]
        estilo, desafio = dados["estilo"], dados["desafio"]
        livre, com_ajuda = JogoLivre(**dados["livre"]), dados["com_ajuda"]
        certo = (
            dados["versao"] == VERSAO
            and type(semente) is int
            and isinstance(rival, str)
            and (nivel is None or isinstance(nivel, str))
            and isinstance(estilo, str)
            and isinstance(com_ajuda, bool)
            and type(desafio) in (int, float)
            and 0 <= desafio <= 1
        )
        if certo:
            accoes = tuple(_ler(j) for j in dados["jogadas"])
            return Guardada(semente, rival, nivel, estilo, desafio, accoes, livre, com_ajuda)
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return None


def apagar(ficheiro: Path) -> None:
    try:
        ficheiro.unlink(missing_ok=True)
    except OSError:
        pass
