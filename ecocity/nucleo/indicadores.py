"""Os seis indicadores, de 0 a 100, e o Índice de Desenvolvimento Sustentável (IDS)."""

from dataclasses import astuple, dataclass

from ecocity.nucleo.ambiente import qualidade_ar
from ecocity.nucleo.balanco import balanco
from ecocity.nucleo.estado import Estado
from ecocity.nucleo.mapa import Casa, distancia

SERVICOS = ("escola", "clinica", "comercio")


@dataclass(frozen=True)
class Indicadores:
    habitacao: float
    transportes: float
    agua: float
    energia: float
    espacos_verdes: float
    qualidade_vida: float


def _cobertura(oferta: float, procura: float) -> float:
    """Parte da procura que é satisfeita, de 0 a 1."""
    return 1.0 if procura == 0 else min(1.0, oferta / procura)


def _media(valores: list[float]) -> float:
    return sum(valores) / len(valores)


class _Bairros:
    """Distâncias entre as habitações de um jogador e o resto da sua cidade."""

    def __init__(self, estado: Estado, jogador: int):
        self.estado = estado
        self.limites = estado.regras["distancias"]
        self.edificios = estado.do_jogador(jogador)
        self.habitacoes = [c for c, tipo in self.edificios if tipo == "habitacao"]

    def perto(self, habitacao: Casa, tipo: str, limite: str) -> bool:
        maximo = self.limites[limite]
        return any(t == tipo and distancia(habitacao, c) <= maximo for c, t in self.edificios)

    def verde(self) -> float:
        """Média de ar limpo e parques perto, de 0 a 1."""
        peso_ar = self.estado.regras["indicadores"]["peso_ar"]
        ar = _media([qualidade_ar(self.estado, h) / 100 for h in self.habitacoes])
        parques = _media([self.perto(h, "parque", "verde") for h in self.habitacoes])
        return peso_ar * ar + (1 - peso_ar) * parques

    def servicos(self) -> float:
        """Parte dos serviços que existe perto de casa, de 0 a 1."""
        return _media([self.perto(h, s, s) for h in self.habitacoes for s in SERVICOS])

    def transportes(self, moradores: int) -> float:
        """Média por morador de quão curto é o trajecto para o emprego, de 0 a 1.

        Os empregos são dados primeiro a quem mora mais perto. Os moradores estão
        repartidos por igual pelas habitações. Quem não tem emprego conta 0.
        """
        maximo = self.estado.regras["indicadores"]["trajecto_maximo"]
        ordem = self.estado.regras.mapa.ordem
        catalogo = self.estado.regras.edificios
        sem_emprego = {h: moradores / len(self.habitacoes) for h in self.habitacoes}
        vagas = {c: catalogo[t].empregos for c, t in self.edificios if catalogo[t].empregos}
        com_paragem = {h: self.perto(h, "paragem", "paragem") for h in self.habitacoes}

        pares = sorted(
            (distancia(h, local), ordem(h), ordem(local), h, local)
            for h in self.habitacoes
            for local in vagas
        )
        total = 0.0
        for passos, _, _, h, local in pares:
            pessoas = min(sem_emprego[h], vagas[local])
            sem_emprego[h] -= pessoas
            vagas[local] -= pessoas
            trajecto = passos / 2 if com_paragem[h] else passos
            total += pessoas * max(0.0, 1 - trajecto / maximo)
        return total / moradores


def indicadores(estado: Estado, jogador: int) -> Indicadores:
    contas = balanco(estado, jogador)
    if contas.moradores == 0:
        return Indicadores(0.0, 0.0, 0.0, 0.0, 0.0, 0.0)

    bairros = _Bairros(estado, jogador)
    transportes = bairros.transportes(contas.moradores)
    verde = bairros.verde()
    agua = _cobertura(contas.agua_oferta, contas.agua_procura)
    luz = _cobertura(contas.energia_oferta, contas.energia_procura)
    renovavel = contas.energia_renovavel / contas.energia_oferta if contas.energia_oferta else 0.0
    bonus = estado.regras["indicadores"]["bonus_renovavel"]

    pesos = estado.regras["cidadao_medio"]
    satisfacao = (
        pesos["trajecto"] * transportes
        + pesos["ar_verde"] * verde
        + pesos["servicos"] * bairros.servicos()
        + pesos["emprego"] * contas.empregados / contas.moradores
        + pesos["agua_luz"] * (agua + luz) / 2
    )
    notas = (
        _cobertura(contas.lugares, contas.procura_habitacao),
        transportes,
        agua,
        luz * (1 - bonus + bonus * renovavel),
        verde,
        satisfacao,
    )
    # O corte em 0 e 100 só apanha erros de arredondamento.
    return Indicadores(*(min(100.0, max(0.0, 100 * n)) for n in notas))


def combinar(valores: Indicadores, peso_media: float, peso_minimo: float) -> float:
    lista = astuple(valores)
    return peso_media * sum(lista) / len(lista) + peso_minimo * min(lista)


def ids(estado: Estado, jogador: int) -> float:
    """IDS = 0,7 × média + 0,3 × pior indicador."""
    return combinar(indicadores(estado, jogador), **estado.regras["ids"])
