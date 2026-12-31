"""Partida em curso vista pela interface. Não usa Pygame, por isso testa-se sem janela."""

from collections import defaultdict
from dataclasses import dataclass

from ecocity.agentes.aleatorio import Aleatorio
from ecocity.agentes.cidadao import Decisao, Opcao, bairros
from ecocity.interface.conversa import Conversa
from ecocity.interface.planeamento import Planeamento
from ecocity.logica.conhecimento import carregar_base
from ecocity.logica.conselheira import aconselhar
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
from ecocity.nucleo.estado import Cidadao, Estado, estado_inicial
from ecocity.nucleo.estradas import casas_novas, procurar_estrada
from ecocity.nucleo.indicadores import Indicadores, combinar, indicadores
from ecocity.nucleo.mapa import Casa
from ecocity.nucleo.regras import Perfil, Regras
from ecocity.nucleo.simulacao import receita
from ecocity.pesquisa.caminhos import PRIORIDADES, Pesquisa

HUMANO, RIVAL = 0, 1
DEMOLIR = "demolir"
POUPAR = "poupar"
PLANEAR = "planear"
KIANDA = "kianda"

NOMES = (
    "Kiala", "Nzinga", "Mateus", "Domingas", "Yuri", "Weza", "Paulino", "Lukeny",
    "Teresa", "Kiluanji", "Ana", "Ndalu", "Isabel", "Mbemba", "Celeste", "Zola",
    "Adão", "Muana", "Rosa", "Njinga", "Tomás", "Luena", "Eva", "Kalunga",
    "Joana", "Samba", "Filipe", "Makiesse",
)  # fmt: skip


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
class Quem:
    """Identifica um cidadão durante toda a partida."""

    jogador: int
    numero: int


@dataclass(frozen=True)
class Ficha:
    """O Raio-X de um cidadão."""

    quem: Quem
    nome: str
    perfil: Perfil
    cidadao: Cidadao
    decisao: Decisao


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
        self.base = carregar_base(regras)
        self.semente = semente
        self.atraso_rival_ms = atraso_rival_ms
        self.ver_pesquisa = False
        self._comecar()

    def _comecar(self) -> None:
        self.rival = Aleatorio(f"{self.semente}-rival")
        self.jogadas: list[Jogada] = []
        self.escolha: str | None = None  # id de um edifício ou DEMOLIR
        self.aviso = ""
        self.novidade = ""  # quem saiu da tua cidade desde a tua última jogada
        self.seguido: Quem | None = None
        self.planeamento: Planeamento | None = None  # aberto pelo "Onde construir?"
        self.conversa: Conversa | None = None  # aberta pela Kianda
        self._mudar(estado_inicial(self.regras))

    def _mudar(self, estado: Estado) -> None:
        self.estado = estado
        self.resumos = (_resumir(estado, HUMANO), _resumir(estado, RIVAL))
        self.parecer = aconselhar(estado, HUMANO, self.base)
        self.espera_ms = self.atraso_rival_ms
        self._previsoes: dict[Casa, Previsao] = {}
        self._medidas: dict[Casa, list[Medida]] = {}
        self._cidadaos = {
            Quem(j, c.numero): (c, decisao)
            for j in (HUMANO, RIVAL)
            for c, decisao in zip(
                estado.cidades[j].moradores, bairros(estado, j).decisoes, strict=True
            )
        }
        if estado.resultado:
            self.planeamento = self.conversa = None
        elif self.planeamento:
            self.planeamento.mudar_estado(estado)
        elif self.conversa:
            self.conversa.mudar_parecer(self.parecer)
        if self.seguido not in self._cidadaos:
            self.seguido = None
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
        if not self.vez_do_humano:
            return False
        if escolha in (POUPAR, PLANEAR, KIANDA):
            return True
        if self.planeamento and escolha != DEMOLIR:
            return not self.planeamento.cheio
        return bool(self.casas_legais.get(escolha))

    @property
    def mensagem(self) -> str:
        """Diz sempre ao jogador o que pode fazer a seguir."""
        if self.aviso:
            return self.aviso
        if self.acabou:
            return "A partida acabou."
        if not self.vez_do_humano:
            return "Agora joga o rival…"
        if self.planeamento:
            return self._mensagem_do_plano(self.planeamento)
        if self.escolha == DEMOLIR:
            return "Clica num edifício teu para o demolir. Botão direito cancela."
        if self.escolha:
            nome = self.regras.edificios[self.escolha].nome
            return f"{nome}: clica numa casa em destaque. Botão direito cancela."
        if self.novidade:
            return f"{self.novidade} É a tua vez."
        return "É a tua vez. Escolhe um edifício em baixo, ou poupa."

    def _mensagem_do_plano(self, plano: Planeamento) -> str:
        if not plano.tipos:
            return f"Plano: escolhe até {plano.opcoes['max_edificios']} edifícios em baixo."
        if plano.casas:
            return "Clica numa casa numerada para construir. Botão direito tira o último."
        if plano.proposta.resposta.desistiu:
            return f"Desisti ao fim de {plano.proposta.resposta.nos} tentativas."
        return "Não cabem todos. O painel diz o que podes mudar. Botão direito tira o último."

    # Cidadãos

    def cidadao(self, quem: Quem) -> Cidadao:
        return self._cidadaos[quem][0]

    def escolhas(self) -> dict[Quem, Opcao]:
        """O que cada cidadão das duas cidades decidiu fazer."""
        return {quem: decisao.escolhida for quem, (_, decisao) in self._cidadaos.items()}

    def nome(self, quem: Quem) -> str:
        # O rival começa a meio da lista, para os dois não terem os mesmos nomes.
        return NOMES[(quem.numero - 1 + quem.jogador * len(NOMES) // 2) % len(NOMES)]

    def ficha(self, quem: Quem | None = None) -> Ficha | None:
        """Ficha de um cidadão ou, sem argumento, do que está a ser seguido."""
        quem = quem or self.seguido
        if quem is None:
            return None
        cidadao, decisao = self._cidadaos[quem]
        return Ficha(quem, self.nome(quem), self.regras.perfis[cidadao.perfil], cidadao, decisao)

    def moradores_de(self, casa: Casa) -> list[Quem]:
        return [quem for quem, (c, _) in self._cidadaos.items() if c.habitacao == casa]

    def seguir(self, quem: Quem | None) -> None:
        """Abre a ficha de um cidadão. Com ``None``, fecha-a."""
        if quem:
            self._fechar_paineis()
        self.seguido = quem
        self.aviso = ""

    def _seguir_na_habitacao(self, moradores: list[Quem]) -> None:
        """Cada clique na mesma habitação passa ao morador seguinte."""
        i = moradores.index(self.seguido) + 1 if self.seguido in moradores else 0
        self.seguir(moradores[i % len(moradores)])

    def _quem_saiu(self, antes: Estado, depois: Estado) -> str:
        ficaram = {c.numero for c in depois.cidades[HUMANO].moradores}
        sairam = [c for c in antes.cidades[HUMANO].moradores if c.numero not in ficaram]
        if not sairam:
            return ""
        nomes = [
            f"{self.nome(Quem(HUMANO, c.numero))} ({self.regras.perfis[c.perfil].nome.lower()})"
            for c in sairam[:2]
        ]
        lista = ", ".join(nomes) + (f" e mais {len(sairam) - 2}" if len(sairam) > 2 else "")
        # Durante a tua jogada só sai quem perdeu a habitação; no fim do turno, quem vive mal.
        motivo = "por ficar sem habitação" if antes.jogador == HUMANO else "por viver mal"
        return f"{'Saiu' if len(sairam) == 1 else 'Saíram'} {motivo}: {lista}."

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

    def _fechar_paineis(self) -> None:
        """A ficha, o plano, a Kianda e a pesquisa usam o mesmo espaço: só um de cada vez."""
        self.seguido = self.planeamento = self.conversa = None
        self.ver_pesquisa = False

    def escolher(self, escolha: str) -> None:
        """Clique no menu. ``POUPAR`` joga logo; o resto espera por uma casa."""
        if not self.vez_do_humano:
            return
        self.cancelar()
        if escolha == POUPAR:
            self._jogar(Poupar())
        elif escolha == PLANEAR:
            self.alternar_plano()
        elif escolha == KIANDA:
            self.alternar_kianda()
        elif self.planeamento and escolha != DEMOLIR:
            self._juntar_ao_plano(self.planeamento, escolha)
        elif self.disponivel(escolha):
            self.planeamento = None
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
        ver = not self.ver_pesquisa
        self._fechar_paineis()
        self.ver_pesquisa = ver

    def alternar_plano(self) -> None:
        """Abre ou fecha o "Onde construir?". Não muda a partida."""
        self.cancelar()
        abrir = not self.planeamento and not self.acabou
        self._fechar_paineis()
        if abrir:
            self.planeamento = Planeamento(self.estado, HUMANO)

    def alternar_kianda(self) -> None:
        """Abre ou fecha a conversa com a Kianda. Não muda a partida."""
        abrir = not self.conversa and not self.acabou
        self._fechar_paineis()
        if abrir:
            self.conversa = Conversa(self.parecer)

    def recuar_kianda(self) -> None:
        """Volta um "Porquê?" atrás. Se já estava na lista, fecha a conversa."""
        if self.conversa and not self.conversa.recuar():
            self.conversa = None

    def _juntar_ao_plano(self, plano: Planeamento, tipo: str) -> None:
        if plano.cheio:
            self.aviso = (
                f"O plano já tem {len(plano.tipos)} edifícios. Botão direito tira o último."
            )
        else:
            plano.juntar(tipo)

    def recuar_plano(self) -> None:
        """Tira o último edifício do plano. Se já não houver nenhum, fecha-o."""
        self.cancelar()
        if self.planeamento and self.planeamento.tipos:
            self.planeamento.tirar(len(self.planeamento.tipos) - 1)
        else:
            self.planeamento = None

    def _construir_do_plano(self, plano: Planeamento, casa: Casa) -> None:
        if casa not in plano.casas:
            explicacao = plano.explicar(casa)
            self.aviso = f"{explicacao[1]}." if explicacao else "Escolhe primeiro um edifício."
            return
        i = plano.casas.index(casa)
        # O edifício sai do plano antes de o refazer, senão os outros mudavam de sítio.
        self.planeamento = None
        try:
            self._jogar(Construir(plano.tipos[i], casa))
        except AccaoIlegal as erro:
            self.aviso = f"{erro}."
        else:
            plano.construido(i, self.estado)
        self.planeamento = plano

    def cancelar(self) -> None:
        self.escolha = None
        self.aviso = ""
        self._previsoes = {}

    def clicar_casa(self, casa: Casa) -> None:
        if self.planeamento:
            if self.vez_do_humano:
                self._construir_do_plano(self.planeamento, casa)
            return
        if self.escolha is None and (moradores := self.moradores_de(casa)):
            self._seguir_na_habitacao(moradores)
            return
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
        if antes.jogador == HUMANO:
            self.novidade = ""
        self.novidade = self._quem_saiu(antes, depois) or self.novidade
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
