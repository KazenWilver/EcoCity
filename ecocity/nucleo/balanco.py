"""Contas de uma cidade num turno: lugares, empregos, energia, água e manutenção."""

from dataclasses import dataclass

from ecocity.nucleo.estado import Estado
from ecocity.nucleo.eventos import factor


def cobertura(oferta: float, procura: float) -> float:
    """Parte da procura que é satisfeita, de 0 a 1."""
    return 1.0 if procura == 0 else min(1.0, oferta / procura)


@dataclass(frozen=True)
class Balanco:
    moradores: int
    lugares: int
    procura_habitacao: int
    empregos: int
    energia_oferta: float
    energia_renovavel: float
    energia_procura: int
    agua_oferta: float
    agua_procura: int
    manutencao: int
    rendimento: int = 0

    @property
    def cobertura_agua(self) -> float:
        return cobertura(self.agua_oferta, self.agua_procura)

    @property
    def cobertura_energia(self) -> float:
        return cobertura(self.energia_oferta, self.energia_procura)


def rendimento_agua(estado: Estado) -> float:
    """Parte da água que as ETA conseguem tirar do rio, de 0 a 1. Uma seca baixa-a."""
    do_rio = min(1.0, estado.rio / estado.regras["rio"]["limiar_agua"])
    return do_rio * factor(estado, "agua")


def balanco(estado: Estado, jogador: int) -> Balanco:
    regras = estado.regras
    tipos = estado.catalogo_de(jogador).values()
    procura, luz = regras["procura"], factor(estado, "energia")
    limpa = sum(t.energia for t in tipos if t.renovavel) * factor(estado, "solar")
    outra = sum(max(0, t.energia) for t in tipos if not t.renovavel)
    return Balanco(
        moradores=len(estado.cidades[jogador].moradores),
        lugares=sum(t.moradores for t in tipos),
        procura_habitacao=procura["inicial"] + round(procura["por_turno"] * estado.turno),
        empregos=sum(t.empregos for t in tipos),
        energia_oferta=(limpa + outra) * luz,
        energia_renovavel=limpa * luz,
        energia_procura=sum(max(0, -t.energia) for t in tipos),
        agua_oferta=sum(max(0, t.agua) for t in tipos) * rendimento_agua(estado),
        agua_procura=sum(max(0, -t.agua) for t in tipos),
        manutencao=sum(t.manutencao for t in tipos),
        rendimento=sum(t.rendimento for t in tipos),
    )
