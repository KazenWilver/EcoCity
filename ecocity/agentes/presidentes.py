"""Os presidentes que se podem escolher para jogar."""

from functools import cache
from math import inf

from ecocity.agentes.aleatorio import Aleatorio
from ecocity.agentes.aprendiz import Aprendiz, carregar_tabela
from ecocity.agentes.reactivo import Reactivo
from ecocity.agentes.registo import Agente
from ecocity.agentes.rival import Minimax, Parceiro, Utilidade
from ecocity.aprendizagem.modelo import Modelo
from ecocity.aprendizagem.qlearning import Tabela
from ecocity.configuracao import carregar
from ecocity.logica.conhecimento import Base

# Do mais simples ao mais completo: nome e o que faz.
AGENTES = {
    "aleatorio": ("Aleatório", "sorteia uma jogada"),
    "reactivo": ("Reactivo", "segue a primeira regra"),
    "qlearning": ("Q-learning", "aprendeu a jogar sozinho"),
    "utilidade": ("Utilidade", "maximiza o seu IDS"),
    "minimax": ("Minimax", "prevê a resposta"),
}
PARCEIRO = "parceiro"  # só joga em equipa, por isso não aparece na lista de rivais
NOMES = {id_: nome for id_, (nome, _) in AGENTES.items()} | {PARCEIRO: "Parceiro"}
ANTECIPA = "antecipa"  # o Minimax que pensa na vez do outro, para o comparar com o normal
SEM_TREINO = "sem_treino"  # o Q-learning com a tabela vazia, para medir o que aprendeu


@cache
def _tabela() -> Tabela | None:
    return carregar_tabela(carregar("ia")["qlearning"])


def criar(
    agente: str, base: Base, semente: int | str, max_ms: float = inf, modelo: Modelo | None = None
) -> Agente:
    """Um presidente novo. A semente serve a quem sorteia: o Aleatório, os empates
    do Q-learning e os níveis mais fracos do Minimax.

    ``max_ms`` limita o tempo de quem compara jogadas. Sem ele, joga sempre igual.
    ``modelo`` reconhece o estilo do adversário. Só serve a quem imagina as jogadas dele.
    """
    if agente in ("qlearning", SEM_TREINO):
        return Aprendiz(base, _tabela() if agente == "qlearning" else None, semente)
    if agente == "aleatorio":
        return Aleatorio(semente)
    if agente == "reactivo":
        return Reactivo(base)
    if agente == "utilidade":
        return Utilidade(base, max_ms)
    classe = Parceiro if agente == PARCEIRO else Minimax
    return classe(base, max_ms, modelo, semente)
