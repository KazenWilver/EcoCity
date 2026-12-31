"""Números e barras que caminham até ao valor novo, em vez de saltarem.

Os painéis pedem ``suave("rio", 82.0)`` em cada imagem e recebem o que devem mostrar agora.
Com "menos movimento" ligado, ou sem uma janela a contar o tempo, recebem logo o valor certo.
"""

from math import exp

DEMORA = 260.0  # ms para andar cerca de dois terços do caminho
PERTO = 0.05  # daqui para baixo, já chegou

_mostrados: dict[str, float] = {}
_alvos: dict[str, float] = {}
_reduzido = False
_ligado = False  # só a janela o liga: os testes e as fotografias vêem logo o valor final


def ligar(sim: bool, menos: bool = False) -> None:
    """``menos``: quem joga pediu para o ecrã se mexer pouco."""
    global _ligado, _reduzido
    _ligado, _reduzido = sim and not menos, menos
    _mostrados.clear()
    _alvos.clear()


def ligado() -> bool:
    return _ligado


def reduzido() -> bool:
    return _reduzido


def esquecer() -> None:
    """Numa partida nova, os números não vêm a correr da partida anterior."""
    _mostrados.clear()
    _alvos.clear()


def passar(ms: float) -> None:
    if not _ligado:
        return
    parte = 1 - exp(-ms / DEMORA)
    for chave, alvo in _alvos.items():
        falta = alvo - _mostrados[chave]
        _mostrados[chave] = alvo if abs(falta) < PERTO else _mostrados[chave] + falta * parte


def suave(chave: str, valor: float) -> float:
    if not _ligado:
        return valor
    _alvos[chave] = valor
    return _mostrados.setdefault(chave, valor)
