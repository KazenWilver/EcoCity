"""Contas de uma cidade num turno: moradores, empregos, energia, água e dinheiro."""

from dataclasses import dataclass

from ecocity.nucleo.estado import Estado


@dataclass(frozen=True)
class Balanco:
    lugares: int
    procura_habitacao: int
    empregos: int
    energia_oferta: int
    energia_renovavel: int
    energia_procura: int
    agua_oferta: float
    agua_procura: int
    manutencao: int

    @property
    def moradores(self) -> int:
        return min(self.lugares, self.procura_habitacao)

    @property
    def empregados(self) -> int:
        return min(self.moradores, self.empregos)


def rendimento_agua(estado: Estado) -> float:
    """Parte da água que as ETA conseguem tirar do rio, de 0 a 1."""
    return min(1.0, estado.rio / estado.regras["rio"]["limiar_agua"])


def balanco(estado: Estado, jogador: int) -> Balanco:
    regras = estado.regras
    tipos = [regras.edificios[tipo] for _, tipo in estado.do_jogador(jogador)]
    procura = regras["procura"]
    return Balanco(
        lugares=sum(t.moradores for t in tipos),
        procura_habitacao=procura["inicial"] + procura["por_turno"] * estado.turno,
        empregos=sum(t.empregos for t in tipos),
        energia_oferta=sum(max(0, t.energia) for t in tipos),
        energia_renovavel=sum(t.energia for t in tipos if t.renovavel),
        energia_procura=sum(max(0, -t.energia) for t in tipos),
        agua_oferta=sum(max(0, t.agua) for t in tipos) * rendimento_agua(estado),
        agua_procura=sum(max(0, -t.agua) for t in tipos),
        manutencao=sum(t.manutencao for t in tipos),
    )


def receita(estado: Estado, jogador: int) -> int:
    """Moedas ganhas (ou perdidas) num turno: impostos menos manutenção."""
    contas = balanco(estado, jogador)
    economia = estado.regras["economia"]
    return (
        economia["imposto_por_morador"] * contas.moradores
        + economia["imposto_por_empregado"] * contas.empregados
        - contas.manutencao
    )
