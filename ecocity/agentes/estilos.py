"""Jogadores simulados com um estilo conhecido. Servem para treinar e testar o classificador.

Cada família joga o mesmo estilo de outra maneira. Todas hesitam, como as pessoas.
"""

import random
from abc import abstractmethod
from dataclasses import asdict, replace
from math import exp

from ecocity.agentes.cidadao import bairros
from ecocity.agentes.registo import Agente, RegistoDecisao
from ecocity.agentes.sitios import Sitios
from ecocity.logica.conhecimento import MELHORA, Base
from ecocity.logica.conselheiro import aconselhar
from ecocity.nucleo.accoes import Accao, Construir, Demolir, Melhorar, Poupar, aplicar_accao
from ecocity.nucleo.ambiente import poluicao_da_cidade
from ecocity.nucleo.estado import Estado
from ecocity.nucleo.eventos import conhecidos
from ecocity.nucleo.indicadores import combinar, indicadores
from ecocity.nucleo.simulacao import receita

EQUILIBRADO = "equilibrado"
SITIOS_POSSIVEIS = 3  # uma pessoa não acerta sempre na melhor casa


class JogadorDeEstilo(Agente):
    """O que é comum às famílias: as jogadas ao acaso e a escolha da casa."""

    familia: str
    max_ruido = 0.30

    def __init__(self, estilo: str, base: Base, semente: int | str):
        self.estilo, self.base = estilo, base
        self.acaso = random.Random(semente)
        self.ruido = self.acaso.uniform(0.05, self.max_ruido)
        # Há quem quase nunca melhore e quem prefira melhorar a construir.
        self.melhora = self.acaso.uniform(0.0, 0.35)

    def decidir(self, estado: Estado) -> RegistoDecisao:
        sitios = Sitios(estado)
        if self.acaso.random() < self.ruido:
            accao = self._ao_acaso(estado, sitios)
        else:
            accao = self._melhorar_favorito(estado, sitios) or self._com_estilo(estado, sitios)
        return RegistoDecisao(self.familia, estado, accao)

    @abstractmethod
    def _com_estilo(self, estado: Estado, sitios: Sitios) -> Accao: ...

    def _construir(self, tipo: str, sitios: Sitios) -> Construir | None:
        """Uma das melhores casas para este edifício, se houver alguma que se possa pagar."""
        casas = sitios.melhores(tipo)[:SITIOS_POSSIVEIS]
        return Construir(tipo, self.acaso.choice(casas)) if casas else None

    def _melhorar(self, tipo: str, sitios: Sitios) -> Melhorar | None:
        casas = sitios.por_melhorar(tipo)
        return Melhorar(casas[0]) if casas else None

    def _melhorar_favorito(self, estado: Estado, sitios: Sitios) -> Melhorar | None:
        """Às vezes, em vez de construir, melhora um edifício de que gosta."""
        if self.acaso.random() >= self.melhora:
            return None
        tipos = self._favoritos(estado) or list(estado.regras.melhorias)
        obras = [obra for tipo in tipos if (obra := self._melhorar(tipo, sitios))]
        return self.acaso.choice(obras) if obras else None

    def _ao_acaso(self, estado: Estado, sitios: Sitios) -> Accao:
        meus = [casa for casa, _ in estado.do_jogador(estado.jogador)]
        sorte = self.acaso.random()
        if sorte < 0.1 and meus:
            return Demolir(self.acaso.choice(meus))
        if sorte < 0.2:
            return Poupar()
        return self._construir(self.acaso.choice(list(estado.regras.edificios)), sitios) or Poupar()

    def _favoritos(self, estado: Estado) -> list[str]:
        return estado.regras["estilos"][self.estilo]["favoritos"]

    def _pedir_conselho(self, estado: Estado, sitios: Sitios) -> Accao:
        """O primeiro conselho do Willfredy que se consegue pagar."""
        for conselho in aconselhar(estado, estado.jogador, self.base).a_seguir:
            fazer = self._melhorar if conselho.grau == MELHORA else self._construir
            if obra := fazer(conselho.tipo, sitios):
                return obra
        return Poupar()


class Gosto(JogadorDeEstilo):
    """Em parte das jogadas constrói algo de que gosta. Nas outras segue os conselhos."""

    familia = "gosto"

    def __init__(self, estilo: str, base: Base, semente: int | str):
        super().__init__(estilo, base, semente)
        self.intensidade = self.acaso.uniform(0.35, 0.75)

    def _com_estilo(self, estado: Estado, sitios: Sitios) -> Accao:
        favoritos = self._favoritos(estado)
        # Sem habitações ninguém vive na cidade: isso qualquer pessoa resolve primeiro.
        if favoritos and sitios.habitacoes and self.acaso.random() < self.intensidade:
            if obra := self._construir(self.acaso.choice(favoritos), sitios):
                return obra
            if self.acaso.random() < 0.5:
                return Poupar()  # junta dinheiro para o que quer
        return self._pedir_conselho(estado, sitios)


# Uma cidade completa sem estilo nenhum, em número de edifícios.
CIDADE_IDEAL = {
    "habitacao": 5, "comercio": 2, "industria": 1, "central_gasoleo": 1, "parque_solar": 1,
    "eta": 1.5, "parque": 2, "escola": 1, "clinica": 1, "paragem": 1, "reciclagem": 1,
}  # fmt: skip


class Meta(JogadorDeEstilo):
    """Tem em mente uma cidade ideal e constrói o que está mais atrasado."""

    familia = "meta"

    def __init__(self, estilo: str, base: Base, semente: int | str):
        super().__init__(estilo, base, semente)
        self._reforco = self.acaso.uniform(1.6, 2.8)
        self._gostos = {tipo: self.acaso.uniform(0.6, 1.4) for tipo in CIDADE_IDEAL}

    def _com_estilo(self, estado: Estado, sitios: Sitios) -> Accao:
        if not sitios.habitacoes:
            return self._construir("habitacao", sitios) or Poupar()
        favoritos = self._favoritos(estado)
        andamento = (estado.turno + 2) / estado.regras.turnos
        feitos = [tipo for _, tipo in estado.do_jogador(estado.jogador)]

        def atraso(tipo: str) -> float:
            meta = CIDADE_IDEAL[tipo] * self._gostos[tipo]
            meta *= self._reforco if tipo in favoritos else 1
            return meta * andamento - feitos.count(tipo)

        for tipo in sorted(CIDADE_IDEAL, key=atraso, reverse=True):
            if atraso(tipo) <= 0:
                break
            if obra := self._construir(tipo, sitios):
                return obra
        return Poupar()


# O que uma pessoa constrói quando vê um indicador em baixo.
REMEDIOS = {
    "habitacao": ("habitacao",),
    "transportes": ("paragem", "comercio", "industria"),
    "agua": ("eta",),
    "energia": ("parque_solar", "central_gasoleo"),
    "espacos_verdes": ("parque", "reciclagem"),
    "qualidade_vida": ("escola", "clinica", "comercio", "parque"),
}


class Alarme(JogadorDeEstilo):
    """Olha para os indicadores e acode ao pior, sem pedir conselho a ninguém.

    A vontade de construir o que gosta compete com o alarme, e baixa por cada um já feito.
    """

    familia = "alarme"

    def __init__(self, estilo: str, base: Base, semente: int | str):
        super().__init__(estilo, base, semente)
        self._vontade = self.acaso.uniform(50, 110)
        self._cansaco = self.acaso.uniform(6, 14)

    def _com_estilo(self, estado: Estado, sitios: Sitios) -> Accao:
        if not sitios.habitacoes:
            return self._construir("habitacao", sitios) or Poupar()
        notas = asdict(indicadores(estado, estado.jogador))
        feitos = [tipo for _, tipo in estado.do_jogador(estado.jogador)]
        pressas = {}
        for indicador, tipos in REMEDIOS.items():
            tipo = self.acaso.choice(tipos)
            pressas[tipo] = (100 - notas[indicador]) * self.acaso.uniform(0.7, 1.3)
        if favoritos := self._favoritos(estado):
            tipo = self.acaso.choice(favoritos)
            repetidos = sum(feitos.count(f) for f in favoritos)
            vontade = self._vontade - self._cansaco * repetidos
            pressas[tipo] = max(pressas.get(tipo, 0), vontade * self.acaso.uniform(0.7, 1.3))
        for tipo in sorted(pressas, key=pressas.get, reverse=True):
            if pressas[tipo] < 8:
                break  # está tudo bem: guarda o dinheiro
            if obra := self._construir(tipo, sitios):
                return obra
        return Poupar()


def _valorizar(estilo: str, estado: Estado, jogador: int) -> float:
    """Quanto a cidade agrada a quem tem este estilo. Não olha para listas de edifícios."""
    cidade, notas = bairros(estado, jogador), indicadores(estado, jogador)
    total = combinar(notas, **estado.regras["ids"])
    if estilo == EQUILIBRADO:
        return total
    if estilo == "industrialista":
        return 0.4 * total + receita(estado, jogador) + 1.5 * cidade.contas.empregos
    if estilo == "ecologista":
        emissoes = poluicao_da_cidade(estado, jogador)
        limpa = cidade.contas.energia_renovavel
        return 0.4 * total + 0.3 * notas.espacos_verdes - 2 * emissoes + 0.8 * limpa
    escolhas = [decisao.escolhida for decisao in cidade.decisoes]
    servicos = sum(e.notas["servicos"] for e in escolhas) / max(1, len(escolhas))
    return 0.4 * total + 60 * servicos + 0.3 * notas.transportes


class Objectivo(JogadorDeEstilo):
    """Experimenta uma jogada de cada tipo e prefere as que mais sobem o que valoriza."""

    familia = "objectivo"
    max_ruido = 0.20

    def __init__(self, estilo: str, base: Base, semente: int | str):
        super().__init__(estilo, base, semente)
        self._hesitacao = self.acaso.uniform(1.0, 4.0)  # em pontos

    def _com_estilo(self, estado: Estado, sitios: Sitios) -> Accao:
        obras = [self._construir(tipo, sitios) for tipo in estado.regras.edificios]
        obras += [self._melhorar(tipo, sitios) for tipo in estado.regras.melhorias]
        jogadas = [obra for obra in obras if obra] + [Poupar()]
        raiz = replace(estado, regras=estado.regras.estimadas, dias={}, eventos=conhecidos(estado))
        eu = estado.jogador
        valores = [_valorizar(self.estilo, aplicar_accao(raiz, j), eu) for j in jogadas]
        melhor = max(valores)
        pesos = [exp((v - melhor) / self._hesitacao) for v in valores]
        return self.acaso.choices(jogadas, pesos)[0]


FAMILIAS = {f.familia: f for f in (Gosto, Meta, Alarme, Objectivo)}
