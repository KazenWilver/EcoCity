"""Os presidentes que se podem escolher para jogar."""

from math import inf

from ecocity.agentes.aleatorio import Aleatorio
from ecocity.agentes.reactivo import Reactivo
from ecocity.agentes.registo import Agente
from ecocity.agentes.rival import Minimax, Utilidade
from ecocity.logica.conhecimento import Base

# Do mais simples ao mais completo: nome e o que faz.
AGENTES = {
    "aleatorio": ("Aleatório", "sorteia uma jogada"),
    "reactivo": ("Reactivo", "segue a primeira regra"),
    "utilidade": ("Utilidade", "maximiza o seu IDS"),
    "minimax": ("Minimax", "prevê a resposta"),
}


def criar(agente: str, base: Base, semente: int | str, max_ms: float = inf) -> Agente:
    """Um presidente novo. Só o Aleatório usa a semente.

    ``max_ms`` limita o tempo de quem compara jogadas. Sem ele, joga sempre igual.
    """
    if agente == "aleatorio":
        return Aleatorio(semente)
    if agente == "reactivo":
        return Reactivo(base)
    return {"utilidade": Utilidade, "minimax": Minimax}[agente](base, max_ms)
