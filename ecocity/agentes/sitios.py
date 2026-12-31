"""Quão boa é cada casa livre para cada edifício. Só ordena: quem decide é o agente."""

from ecocity.csp.plano_urbano import filtro_de_sitios
from ecocity.logica.percepcao import SERVICOS
from ecocity.nucleo.ambiente import poluicao_em
from ecocity.nucleo.estado import Estado
from ecocity.nucleo.estradas import contar_casas_novas, contar_saidas
from ecocity.nucleo.mapa import Casa, Zona, distancia


class Sitios:
    """As casas onde quem joga pode construir agora, com os pontos de cada uma."""

    def __init__(self, estado: Estado):
        regras, jogador = estado.regras, estado.jogador
        self.estado, self.regras, self.pesos = estado, regras, regras["sitios"]
        self.ruas_novas = contar_casas_novas(estado, jogador)
        self._permitidas = filtro_de_sitios(estado, jogador)
        self._ar: dict[Casa, float] = {}

        self.maximos = {s: regras["distancias"][limite] for s, limite in SERVICOS.items()}
        meus = estado.do_jogador(jogador)
        self.habitacoes = [c for c, tipo in meus if regras.edificios[tipo].moradores]
        self.resto = [c for c, tipo in meus if not regras.edificios[tipo].moradores]
        self._longe = {True: self._somar_distancias(self.resto)}
        self._longe[False] = self._somar_distancias(self.habitacoes)
        self.servicos = [(c, tipo) for c, tipo in meus if tipo in SERVICOS]
        self.servidas = {
            (h, tipo)
            for h in self.habitacoes
            for c, tipo in self.servicos
            if distancia(h, c) <= self.maximos[tipo] + estado.dados(c).alcance
        }

    def _somar_distancias(self, casas: list[Casa]) -> tuple[list[int], list[int]]:
        """A soma das distâncias a ``casas``, em separado para cada coluna e cada linha."""
        mapa = self.regras.mapa
        return (
            [sum(abs(x - c[0]) for c in casas) for x in range(mapa.colunas)],
            [sum(abs(y - c[1]) for c in casas) for y in range(mapa.linhas)],
        )

    def ar(self, casa: Casa) -> float:
        if casa not in self._ar:
            self._ar[casa] = poluicao_em(self.estado, casa)
        return self._ar[casa]

    def pontos(self, tipo: str, casa: Casa) -> float:
        """Os pesos estão em ``ia.toml``, na secção ``[sitios]``."""
        dados, pesos = self.regras.edificios[tipo], self.pesos
        total = -pesos["rua"] * self.ruas_novas[casa]

        # Trajectos curtos: as habitações perto do resto, e o resto perto das habitações.
        if ligar := self.resto if dados.moradores else self.habitacoes:
            colunas, linhas = self._longe[dados.moradores > 0]
            total -= pesos["perto"] * (colunas[casa[0]] + linhas[casa[1]]) / len(ligar)
        if tipo in SERVICOS:
            for h in self.habitacoes:
                if distancia(h, casa) <= self.maximos[tipo]:
                    total += pesos["repetir" if (h, tipo) in self.servidas else "servir"]
        if dados.moradores:
            perto = {
                s
                for c, s in self.servicos
                if distancia(c, casa) <= self.maximos[s] + self.estado.dados(c).alcance
            }
            total += pesos["servir"] * len(perto) - pesos["ar"] * self.ar(casa)
        if dados.poluicao > 0:
            alcance = self.regras["ar"]["alcance"]
            proximas = (max(0, 1 - distancia(h, casa) / alcance) for h in self.habitacoes)
            total -= pesos["ar"] * dados.poluicao * sum(proximas)
        elif dados.poluicao < 0:
            total += pesos["limpar"] * self.ar(casa)
            na_margem = tipo == "parque" and self.regras.mapa.zona(casa) is Zona.MARGEM
            if na_margem and self.estado.rio < 100:
                total += pesos["margem"]
        return total

    def melhores(self, tipo: str) -> list[Casa]:
        """As casas que se podem pagar e que as regras do CSP permitem, da melhor para a pior."""
        saldo = self.estado.cidades[self.estado.jogador].saldo
        folga = saldo - self.regras.edificios[tipo].custo
        custo_rua = self.regras["economia"]["custo_estrada"]
        casas = [
            c
            for c in self._permitidas(tipo, self.ruas_novas)
            if custo_rua * self.ruas_novas[c] <= folga
        ]
        return sorted(casas, key=lambda c: (-self.pontos(tipo, c), self.regras.mapa.ordem(c)))

    def estraga(self, casa: Casa) -> float:
        """Quanto o edifício desta casa suja o ar das habitações da cidade."""
        alcance = self.regras["ar"]["alcance"]
        proximas = (max(0, alcance - distancia(h, casa)) for h in self.habitacoes)
        return self.estado.dados(casa).poluicao * sum(proximas)

    def por_melhorar(self, tipo: str) -> list[Casa]:
        """Os edifícios deste tipo que se podem melhorar agora, do que mais ganha para o que menos.

        Ganha mais o que suja mais as habitações e, sem poluição, o que está perto de mais casas.
        """
        estado, melhoria = self.estado, self.regras.melhorias.get(tipo)
        if melhoria is None or melhoria.custo > estado.cidades[estado.jogador].saldo:
            return []
        casas = [
            c
            for c, t in estado.do_jogador(estado.jogador)
            if t == tipo and not estado.edificios[c].melhorado
        ]
        colunas, linhas = self._longe[False]

        def interesse(casa: Casa) -> tuple:
            longe = colunas[casa[0]] + linhas[casa[1]]
            ar = self.ar(casa) if melhoria.dados.moradores else 0
            return -max(0, self.estraga(casa)), ar, longe, self.regras.mapa.ordem(casa)

        return sorted(casas, key=interesse)

    def tranca(self, casa: Casa) -> bool:
        """Se construir aqui deixa a cidade quase sem casas para onde crescer."""
        minimo = self.regras["minimax"]["saida_minima"]
        return contar_saidas(self.estado, self.estado.jogador, casa, ate=minimo) < minimo
