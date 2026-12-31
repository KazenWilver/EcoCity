"""Onde cabem os próximos edifícios? Traduz a cidade para um CSP e explica a resposta."""

from collections.abc import Callable, Iterable
from dataclasses import dataclass, replace
from itertools import combinations

from ecocity.csp.problema import Atribuicao, Problema, Restricao, binaria
from ecocity.csp.resolvedor import Resposta, resolver
from ecocity.nucleo.estado import Estado
from ecocity.nucleo.estradas import casas_novas, procurar_estrada
from ecocity.nucleo.mapa import Casa, Mapa, Zona, distancia
from ecocity.nucleo.simulacao import receita

# Famílias de restrições. As duas primeiras são leis do mapa e nunca se relaxam.
LIGACAO, ESPACO = "ligacao", "espaco"
POLUICAO, SERVICO, AGUA, ORCAMENTO = "poluicao", "servico", "agua", "orcamento"
RELAXAVEIS = (POLUICAO, SERVICO, AGUA, ORCAMENTO)

Ruas = dict[Casa, tuple[Casa, ...]]
Falha = Callable[[Casa], bool]


def _nunca(casa: Casa) -> bool:
    return False


@dataclass(frozen=True)
class PlanoUrbano:
    """O CSP de um plano. A variável ``i`` é o edifício ``tipos[i]``."""

    tipos: tuple[str, ...]
    problema: Problema
    ruas: Ruas  # casas de rua nova de cada casa que se consegue ligar
    eliminadas: tuple[dict[Casa, str], ...]  # por edifício: a família que riscou a casa
    custos: tuple[dict[Casa, int], ...]  # por edifício: moedas em cada casa, com a rua
    orcamento: int

    def custo(self, casas: Iterable[Casa]) -> int:
        return sum(custos[casa] for custos, casa in zip(self.custos, casas, strict=True))

    def porque_nao(self, i: int, casa: Casa, solucao: Atribuicao | None) -> str | None:
        """A família que impede o edifício ``i`` nesta casa, com os outros na solução.

        Pergunta às mesmas restrições que o resolvedor usou. ``None``: a casa serve.
        """
        if casa not in self.ruas:
            return LIGACAO
        if casa in self.eliminadas[i]:
            return self.eliminadas[i][casa]
        if solucao is None:
            return None
        tentativa = solucao | {i: casa}
        violadas = [r.nome for r in self.problema.restricoes_de[i] if not r.possivel(tentativa)]
        return violadas[0] if violadas else None


@dataclass(frozen=True)
class Proposta:
    """A resposta a "Onde construir?"."""

    plano: PlanoUrbano
    resposta: Resposta
    relaxar: tuple[tuple[str, ...], ...] = ()  # alternativas, só quando não há solução

    @property
    def casas(self) -> tuple[Casa, ...] | None:
        """Uma casa por edifício, pela ordem do plano."""
        solucao = self.resposta.solucao
        return None if solucao is None else tuple(solucao[i] for i in range(len(solucao)))


def ruas_possiveis(estado: Estado, jogador: int) -> Ruas:
    """As casas livres que se ligam à ponte e a rua nova que cada uma exige."""
    chave = ("ruas_possiveis", jogador)
    if chave not in estado.memo:
        ruas: Ruas = {}
        for casa in estado.regras.mapa.terreno_de(jogador):
            if estado.livre(casa):
                pesquisa = procurar_estrada(estado, jogador, casa)
                if pesquisa.caminho is not None:
                    ruas[casa] = casas_novas(estado, pesquisa)
        estado.memo[chave] = ruas
    return estado.memo[chave]


def orcamento_previsto(estado: Estado, jogador: int, edificios: int) -> int:
    """Constrói-se um por turno: até ao último, a cidade ainda recebe algumas vezes."""
    espera = max(0, edificios - 1)
    return estado.cidades[jogador].saldo + espera * receita(estado, jogador)


def distancia_ao_rio(mapa: Mapa, casa: Casa) -> int:
    rio = [x for x in range(mapa.colunas) if mapa.zona((x, casa[1])) is Zona.RIO]
    return min(abs(casa[0] - x) for x in rio)


class _Regras:
    """As regras da secção 4.4 do plano, ditas uma vez para o mapa e para o plano."""

    def __init__(self, estado: Estado, jogador: int):
        self.catalogo, self.mapa = estado.regras.edificios, estado.regras.mapa
        self.opcoes, self.maximos = estado.regras["csp"], estado.regras["distancias"]
        # A poluição atravessa o rio, por isso contam os edifícios das duas cidades.
        self.existentes = [(e.tipo, casa) for casa, e in estado.edificios.items()]
        self.habitacoes = [c for c, t in estado.do_jogador(jogador) if self.e_habitacao(t)]

    def e_habitacao(self, tipo: str) -> bool:
        return self.catalogo[tipo].moradores > 0

    def incompativeis(self, a: str, b: str) -> bool:
        """Um polui e o outro é uma habitação ou uma escola."""
        sensiveis = self.opcoes["longe_de_poluentes"]
        return any(self.catalogo[x].poluicao > 0 and y in sensiveis for x, y in ((a, b), (b, a)))

    def afastados(self, a: Casa, b: Casa) -> bool:
        return distancia(a, b) >= self.opcoes["distancia_poluentes"]

    def precisa_de_habitacao(self, tipo: str) -> bool:
        return tipo in self.opcoes["perto_de_habitacao"]

    def serve(self, tipo: str, casa: Casa, habitacoes: Iterable[Casa]) -> bool:
        return any(distancia(casa, h) <= self.maximos[tipo] for h in habitacoes)

    # Restrições unárias: cada uma diz se um edifício deste tipo falha numa casa.

    def longe_do_rio(self, tipo: str) -> Falha:
        if self.catalogo[tipo].agua <= 0:
            return _nunca
        return lambda casa: distancia_ao_rio(self.mapa, casa) > self.opcoes["distancia_rio"]

    def ar_mau(self, tipo: str) -> Falha:
        maus = [onde for outro, onde in self.existentes if self.incompativeis(tipo, outro)]
        return lambda casa: not all(self.afastados(casa, onde) for onde in maus)

    def sem_habitacao(self, tipo: str) -> Falha:
        if not self.precisa_de_habitacao(tipo):
            return _nunca
        return lambda casa: not self.serve(tipo, casa, self.habitacoes)

    def unarias(self, tipo: str) -> dict[str, Falha]:
        return {
            AGUA: self.longe_do_rio(tipo),
            POLUICAO: self.ar_mau(tipo),
            SERVICO: self.sem_habitacao(tipo),
        }


def filtro_de_sitios(estado: Estado, jogador: int) -> Callable[[str, Iterable[Casa]], list[Casa]]:
    """Para um só edifício não é preciso procurar: basta riscar as casas proibidas."""
    regras = _Regras(estado, jogador)

    def permitidas(tipo: str, casas: Iterable[Casa]) -> list[Casa]:
        falhas = [falha for falha in regras.unarias(tipo).values() if falha is not _nunca]
        return [c for c in casas if not any(falha(c) for falha in falhas)]

    return permitidas


def _restricoes(regras: _Regras, plano: PlanoUrbano) -> list[Restricao]:
    """Restrições entre edifícios do plano."""
    tipos, ruas = plano.tipos, plano.ruas
    restricoes = []

    def cabem(a: Casa, b: Casa) -> bool:
        return a != b and a not in ruas[b] and b not in ruas[a]

    for a, b in combinations(range(len(tipos)), 2):
        restricoes.append(binaria(ESPACO, a, b, cabem))
        if regras.incompativeis(tipos[a], tipos[b]):
            restricoes.append(binaria(POLUICAO, a, b, regras.afastados))

    novas = tuple(i for i, tipo in enumerate(tipos) if regras.e_habitacao(tipo))
    for i, tipo in enumerate(tipos):
        if novas and regras.precisa_de_habitacao(tipo):
            restricoes.append(_servico(regras, i, tipo, novas))
    if tipos:
        restricoes.append(_orcamento(plano))
    return restricoes


def _servico(regras: _Regras, i: int, tipo: str, novas: tuple[int, ...]) -> Restricao:
    """Basta uma habitação perto, do mapa ou do plano."""

    def possivel(atribuicao: Atribuicao) -> bool:
        if i not in atribuicao or regras.serve(tipo, atribuicao[i], regras.habitacoes):
            return True
        if any(n not in atribuicao for n in novas):
            return True  # a que falta ainda pode ficar perto
        return regras.serve(tipo, atribuicao[i], [atribuicao[n] for n in novas])

    return Restricao(SERVICO, (i, *novas), possivel)


def _orcamento(plano: PlanoUrbano) -> Restricao:
    """Os que faltam contam pelo preço mínimo."""
    minimos = [min(custos.values(), default=0) for custos in plano.custos]

    def possivel(atribuicao: Atribuicao) -> bool:
        total = sum(
            custos[atribuicao[i]] if i in atribuicao else minimos[i]
            for i, custos in enumerate(plano.custos)
        )
        return total <= plano.orcamento

    return Restricao(ORCAMENTO, tuple(range(len(plano.tipos))), possivel)


def montar(
    estado: Estado,
    jogador: int,
    tipos: Iterable[str],
    ignorar: Iterable[str] = (),
    preferidas: Iterable[Casa] = (),
    pontos: Callable[[str, Casa], float] | None = None,
) -> PlanoUrbano:
    """O CSP para colocar ``tipos``. ``ignorar`` diz que famílias ficam de fora.

    Os domínios vêm por ordem de rua nova ou, se houver, de ``pontos(tipo, casa)``, do
    maior para o menor. ``preferidas`` são casas a tentar primeiro.
    """
    tipos, ignorar = tuple(tipos), frozenset(ignorar)
    regras, ruas = _Regras(estado, jogador), ruas_possiveis(estado, jogador)
    custo_rua = estado.regras["economia"]["custo_estrada"]
    preferidas = dict(enumerate(preferidas))

    if any(regras.e_habitacao(t) for t in tipos):
        # A habitação pode vir no plano: o serviço passa a ligar variáveis.
        fora = ignorar | {SERVICO}
    else:
        fora = ignorar

    def ordem(i: int, casa: Casa) -> tuple:
        valor = -pontos(tipos[i], casa) if pontos else len(ruas[casa])
        return casa != preferidas.get(i), valor, regras.mapa.ordem(casa)

    dominios, eliminadas = {}, []
    for i, tipo in enumerate(tipos):
        riscadas: dict[Casa, str] = {}
        for familia, falha in regras.unarias(tipo).items():
            if familia not in fora:
                riscadas |= {c: familia for c in ruas if c not in riscadas and falha(c)}
        eliminadas.append(riscadas)
        livres = (c for c in ruas if c not in riscadas)
        dominios[i] = tuple(sorted(livres, key=lambda c, i=i: ordem(i, c)))
    custos = tuple(
        {c: regras.catalogo[t].custo + custo_rua * len(rua) for c, rua in ruas.items()}
        for t in tipos
    )
    orcamento = orcamento_previsto(estado, jogador, len(tipos))
    plano = PlanoUrbano(tipos, Problema(dominios, ()), ruas, tuple(eliminadas), custos, orcamento)
    restricoes = [r for r in _restricoes(regras, plano) if r.nome not in ignorar]
    return replace(plano, problema=Problema(dominios, tuple(restricoes)))


def propor(
    estado: Estado, jogador: int, tipos: Iterable[str], preferidas: Iterable[Casa] = ()
) -> Proposta:
    """Uma casa para cada edifício ou, se não couberem todos, o que se pode relaxar."""
    opcoes = estado.regras["csp"]
    ajudas = {nome: opcoes[nome] for nome in ("mrv", "forward_checking", "ac3", "max_nos")}
    tipos = tuple(tipos)
    plano = montar(estado, jogador, tipos, preferidas=preferidas)
    resposta = resolver(plano.problema, **ajudas)
    if resposta.solucao is not None or resposta.desistiu:
        return Proposta(plano, resposta)

    for quantas in range(1, len(RELAXAVEIS) + 1):
        servem = tuple(
            familias
            for familias in combinations(RELAXAVEIS, quantas)
            if resolver(montar(estado, jogador, tipos, familias).problema, **ajudas).solucao
        )
        if servem:
            return Proposta(plano, resposta, servem)
    return Proposta(plano, resposta)
