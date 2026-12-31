"""Os presidentes que se podem escolher para jogar."""

from math import inf

from ecocity.agentes.aleatorio import Aleatorio
from ecocity.agentes.reactivo import Reactivo
from ecocity.agentes.registo import Agente
from ecocity.agentes.rival import Minimax, Utilidade
from ecocity.aprendizagem.modelo import Modelo
from ecocity.logica.conhecimento import Base

# Do mais simples ao mais completo: nome e o que faz.
AGENTES = {
    "aleatorio": ("Aleatório", "sorteia uma jogada"),
    "reactivo": ("Reactivo", "segue a primeira regra"),
    "utilidade": ("Utilidade", "maximiza o seu IDS"),
    "minimax": ("Minimax", "prevê a resposta"),
}


def criar(
    agente: str, base: Base, semente: int | str, max_ms: float = inf, modelo: Modelo | None = None
) -> Agente:
    """Um presidente novo. A semente serve ao Aleatório e aos níveis mais fracos do Minimax.

    ``max_ms`` limita o tempo de quem compara jogadas. Sem ele, joga sempre igual.
    ``modelo`` reconhece o estilo do adversário. Só serve a quem imagina as jogadas dele.
    """
    if agente == "aleatorio":
        return Aleatorio(semente)
    if agente == "reactivo":
        return Reactivo(base)
    if agente == "utilidade":
        return Utilidade(base, max_ms)
    return Minimax(base, max_ms, modelo, semente)
