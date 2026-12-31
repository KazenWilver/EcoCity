"""As missões: subir, em poucos turnos, uma área que o jogador costuma descurar."""

from collections.abc import Mapping
from dataclasses import dataclass

from ecocity.aprendizagem.modelo import EstiloPrevisto
from ecocity.nucleo.regras import INDICADORES, Regras


@dataclass(frozen=True)
class Missao:
    area: str  # um dos seis indicadores
    alvo: int
    prazo: int  # o último turno em que ainda conta
    estilo: str | None = None  # o que a escolheu; ``None`` se é só a área mais fraca

    def cumprida(self, notas: Mapping[str, float]) -> bool:
        return notas[self.area] >= self.alvo


def subida(regras: Regras, desafio: float) -> float:
    """Quantos pontos se pede: do menor ao maior, conforme o desafio."""
    menor, maior = regras["missoes"]["subida"]
    return menor + (maior - menor) * desafio


def escolher(
    regras: Regras,
    notas: Mapping[str, float],
    turno: int,
    desafio: float,
    previsto: EstiloPrevisto | None,
) -> Missao | None:
    """A missão a dar no fim de ``turno``.

    ``None`` se for cedo, se já não houver tempo ou se nenhuma área tiver por onde subir.
    """
    opcoes = regras["missoes"]
    prazo = turno + opcoes["turnos"]
    if turno < opcoes["primeira"] or prazo > regras.turnos:
        return None
    # Acima disto, já nem a menor das subidas cabe.
    fracas = [a for a in INDICADORES if notas[a] <= opcoes["teto"] - opcoes["subida"][0]]
    if not fracas:
        return None
    descuradas = []
    if previsto and previsto.confianca >= regras["estilo"]["confianca"]:
        descura = regras["estilos"][previsto.estilo]["descura"]
        descuradas = [a for a in fracas if a in descura]
    area = min(descuradas or fracas, key=lambda a: notas[a])
    alvo = round(min(opcoes["teto"], notas[area] + subida(regras, desafio)))
    return Missao(area, alvo, prazo, previsto.estilo if descuradas else None)
