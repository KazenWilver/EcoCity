"""Os presidentes que se podem escolher para jogar."""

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


def criar(agente: str, base: Base, semente: int | str) -> Agente:
    """Um presidente novo. Só o Aleatório usa a semente."""
    if agente == "aleatorio":
        return Aleatorio(semente)
    return {"reactivo": Reactivo, "utilidade": Utilidade, "minimax": Minimax}[agente](base)
