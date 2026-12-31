"""Partida em curso vista pela interface. Não usa Pygame, por isso testa-se sem janela."""

from collections import defaultdict
from dataclasses import dataclass

from ecocity.agentes.aleatorio import Aleatorio
from ecocity.agentes.cidadao import bairros
from ecocity.nucleo.accoes import (
    Accao,
    AccaoIlegal,
    Construir,
    Demolir,
    Poupar,
    accoes_legais,
    aplicar_accao,
    planear_obra,
)
from ecocity.nucleo.balanco import Balanco
from ecocity.nucleo.estado import Estado, estado_inicial
from ecocity.nucleo.estradas import casas_novas, procurar_estrada
from ecocity.nucleo.indicadores import Indicadores, combinar, indicadores
from ecocity.nucleo.mapa import Casa
from ecocity.nucleo.regras import Regras
from ecocity.nucleo.simulacao import receita
from ecocity.pesquisa.caminhos import PRIORIDADES, Pesquisa

HUMANO, RIVAL = 0, 1
DEMOLIR = "demolir"
POUPAR = "poupar"


@dataclass(frozen=True)
class Resumo:
    """Números de uma cidade que o ecrã mostra. Calculam-se uma vez por jogada."""

    indicadores: Indicadores
    ids: float
    balanco: Balanco
    empregados: int
    procuram_emprego: int
    sairam: int
    receita: int


@dataclass(frozen=True)
class Jogada:
    turno: int
    jogador: int
    texto: str
    casa: Casa | None
    opcoes: int  # quantas acções eram permitidas


@dataclass(frozen=True)
class Previsao:
    """O que acontece se o jogador clicar nesta casa."""

    legal: bool
    texto: str
    estrada: tuple[Casa, ...] = ()


@dataclass(frozen=True)
class Medida:
    """O que um algoritmo faria para ligar uma casa à ponte."""

    algoritmo: str
    em_uso: bool
    pesquisa: Pesquisa
    casas_novas: int
    moedas: int


@dataclass(frozen=True)
class Desfecho:
    titulo: str
    explicacao: str


def _resumir(estado: Estado, jogador: int) -> Resumo:
    notas, cidade = indicadores(estado, jogador), bairros(estado, jogador)
    return Resumo(
        indicadores=notas,
        ids=combinar(notas, **estado.regras["ids"]),
        balanco=cidade.contas,
        empregados=cidade.empregados,
        procuram_emprego=cidade.procuram_emprego,
        sairam=estado.cidades[jogador].sairam,
        receita=receita(estado, jogador),
    )


class Sessao:
    """Recebe pedidos do jogador e faz o rival jogar. O humano é sempre a cidade 1."""

    def __init__(self, regras: Regras, semente: int, atraso_rival_ms: int):
        self.regras = regras
        self.semente = semente
        self.atraso_rival_ms = atraso_rival_ms
        self.ver_pesquisa = False
        self._comecar()

    def _comecar(self) -> None:
        self.rival = Aleatorio(f"{self.semente}-rival")
        self.jogadas: list[Jogada] = []
        self.escolha: str | None = None  # id de um edifício ou DEMOLIR
        self.aviso = ""
        self._mudar(estado_inicial(self.regras))

    def _mudar(self, estado: Estado) -> None:
        self.estado = estado
        self.resumos = (_resumir(estado, HUMANO), _resumir(estado, RIVAL))
        self.espera_ms = self.atraso_rival_ms
        self._previsoes: dict[Casa, Previsao] = {}
        self._medidas: dict[Casa, list[Medida]] = {}
        legais = accoes_legais(estado)
        self.opcoes = len(legais)
        self.casas_legais: dict[str, set[Casa]] = defaultdict(set)
        for accao in legais:
            match accao:
                case Construir(tipo, casa):
                    self.casas_legais[tipo].add(casa)
                case Demolir(casa):
                    self.casas_legais[DEMOLIR].add(casa)

    # Perguntas

    @property
    def acabou(self) -> bool:
        return self.estado.resultado is not None

    @property
    def vez_do_humano(self) -> bool:
        return not self.acabou and self.estado.jogador == HUMANO

    @property
    def ultima_do_rival(self) -> Jogada | None:
        return next((j for j in reversed(self.jogadas) if j.jogador == RIVAL), None)

    def disponivel(self, escolha: str) -> bool:
        """Diz se há pelo menos uma casa onde a escolha é permitida agora."""
        return self.vez_do_humano and (escolha == POUPAR or bool(self.casas_legais.get(escolha)))

    @property
    def mensagem(self) -> str:
        """Diz sempre ao jogador o que pode fazer a seguir."""
        if self.aviso:
            return self.aviso
        if self.acabou:
            return "A partida acabou."
        if not self.vez_do_humano:
            return "Agora joga o rival…"
        if self.escolha == DEMOLIR:
            return "Clica num edifício teu para o demolir. Botão direito cancela."
        if self.escolha:
            nome = self.regras.edificios[self.escolha].nome
            return f"{nome}: clica numa casa em destaque. Botão direito cancela."
        return "É a tua vez. Escolhe um edifício em baixo, ou poupa."

    def prever(self, casa: Casa) -> Previsao | None:
        """Custo ou motivo de recusa da escolha actual nesta casa."""
        if not self.vez_do_humano or self.escolha is None:
            return None
        if casa not in self._previsoes:
            self._previsoes[casa] = self._calcular_previsao(casa)
        return self._previsoes[casa]

    def _calcular_previsao(self, casa: Casa) -> Previsao:
        if self.escolha == DEMOLIR:
            edificio = self.estado.edificios.get(casa)
            if edificio is None:
                return Previsao(False, "Não há nenhum edifício nessa casa")
            if edificio.dono != HUMANO:
                return Previsao(False, "Esse edifício é do adversário")
            nome = self.regras.edificios[edificio.tipo].nome
            return Previsao(True, f"Demolir {nome}: grátis, mas não devolve dinheiro")
        try:
            obra = planear_obra(self.estado, Construir(self.escolha, casa))
        except AccaoIlegal as erro:
            return Previsao(False, str(erro))
        base = self.regras.edificios[self.escolha].custo
        if obra.custo == base:
            return Previsao(True, f"{base} moedas")
        texto = f"{base} + {obra.custo - base} de estrada = {obra.custo} moedas"
        return Previsao(True, texto, obra.estrada)

    def comparar_algoritmos(self, casa: Casa) -> list[Medida]:
        """Os cinco algoritmos na mesma casa. Vazia se dali não se chega à ponte."""
        if casa not in self._medidas:
            self._medidas[casa] = self._medir(casa)
        return self._medidas[casa]

    def _medir(self, casa: Casa) -> list[Medida]:
        estado = self.estado
        if not self.regras.mapa.pode_construir(HUMANO, casa) or not estado.livre(casa):
            return []
        medidas = []
        for algoritmo in PRIORIDADES:
            pesquisa = procurar_estrada(estado, HUMANO, casa, algoritmo)
            if pesquisa.caminho is None:
                return []
            novas = len(casas_novas(estado, pesquisa))
            moedas = novas * self.regras["economia"]["custo_estrada"]
            em_uso = algoritmo == self.regras["pesquisa"]["algoritmo"]
            medidas.append(Medida(algoritmo, em_uso, pesquisa, novas, moedas))
        return medidas

    def desfecho(self) -> Desfecho | None:
        resultado = self.estado.resultado
        if resultado is None:
            return None
        titulo = {HUMANO: "Ganhaste!", RIVAL: "Ganhou o rival", None: "Empate"}[resultado.vencedor]
        limite = self.regras["economia"]["turnos_falencia"]
        if self.estado.rio <= 0:
            return Desfecho("Perderam as duas cidades", "A poluição matou o rio que partilhavam.")
        if any(c.turnos_negativos >= limite for c in self.estado.cidades):
            quem = {
                HUMANO: "O rival foi à falência",
                RIVAL: "A tua cidade foi à falência",
                None: "As duas cidades foram à falência",
            }[resultado.vencedor]
            if resultado.vencedor is None:
                titulo = "Ninguém ganhou"
            return Desfecho(titulo, f"{quem}: {limite} turnos seguidos com saldo negativo.")
        return Desfecho(titulo, "Fim dos turnos: ganha a cidade com o maior IDS.")

    # Pedidos

    def escolher(self, escolha: str) -> None:
        """Clique no menu. ``POUPAR`` joga logo; o resto espera por uma casa."""
        if not self.vez_do_humano:
            return
        self.cancelar()
        if escolha == POUPAR:
            self._jogar(Poupar())
        elif self.disponivel(escolha):
            self.escolha = escolha
        else:
            self.aviso = self._porque_indisponivel(escolha)

    def _porque_indisponivel(self, escolha: str) -> str:
        if escolha == DEMOLIR:
            return "Ainda não tens edifícios para demolir."
        tipo = self.regras.edificios[escolha]
        saldo = self.estado.cidades[HUMANO].saldo
        if tipo.custo > saldo:
            return f"{tipo.nome} custa {tipo.custo} moedas e só tens {saldo}."
        return f"{tipo.nome}: com a estrada, não há nenhuma casa ao teu alcance."

    def alternar_pesquisa(self) -> None:
        """Mostra ou esconde a pesquisa da estrada. Não muda a partida."""
        self.ver_pesquisa = not self.ver_pesquisa

    def cancelar(self) -> None:
        self.escolha = None
        self.aviso = ""
        self._previsoes = {}

    def clicar_casa(self, casa: Casa) -> None:
        if not self.vez_do_humano:
            return
        if self.escolha is None:
            self.aviso = "Escolhe primeiro um edifício em baixo."
            return
        accao = Demolir(casa) if self.escolha == DEMOLIR else Construir(self.escolha, casa)
        try:
            self._jogar(accao)
        except AccaoIlegal as erro:
            self.aviso = f"{erro}."

    def passar_tempo(self, ms: int) -> None:
        """Faz o rival jogar quando a espera acaba."""
        if self.acabou or self.estado.jogador != RIVAL:
            return
        self.espera_ms -= ms
        if self.espera_ms <= 0:
            self._jogar(self.rival.escolher(self.estado))

    def recomecar(self) -> None:
        """Partida nova, com a semente seguinte para o rival jogar de outra forma."""
        self.semente += 1
        self._comecar()

    def _jogar(self, accao: Accao) -> None:
        antes, opcoes = self.estado, self.opcoes
        depois = aplicar_accao(antes, accao)  # se for ilegal, nada mudou
        texto, casa = self._descrever(antes, accao)
        self.jogadas.append(Jogada(antes.turno, antes.jogador, texto, casa, opcoes))
        self.cancelar()
        self._mudar(depois)

    def _descrever(self, estado: Estado, accao: Accao) -> tuple[str, Casa | None]:
        match accao:
            case Construir(tipo, casa):
                return f"Construiu {self.regras.edificios[tipo].nome}", casa
            case Demolir(casa):
                nome = self.regras.edificios[estado.edificios[casa].tipo].nome
                return f"Demoliu {nome}", casa
            case _:
                return "Poupou", None
