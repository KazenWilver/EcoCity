"""Partida em curso vista pela interface. Não usa Pygame, por isso testa-se sem janela."""

from collections import defaultdict
from concurrent.futures import BrokenExecutor, Executor, Future
from dataclasses import dataclass, replace
from math import inf
from pathlib import Path
from random import Random

from ecocity.agentes.cidadao import Decisao, Opcao, bairros
from ecocity.agentes.estilos import EQUILIBRADO
from ecocity.agentes.presidentes import AGENTES, criar
from ecocity.agentes.presidentes import NOMES as NOMES_DOS_AGENTES
from ecocity.agentes.registo import Agente, RegistoDecisao
from ecocity.agentes.rival import Minimax, Utilidade
from ecocity.aprendizagem import estudo
from ecocity.aprendizagem.acompanhamento import Acompanhamento
from ecocity.aprendizagem.desafio import Forca
from ecocity.aprendizagem.estudo import Estudo
from ecocity.aprendizagem.modelo import Modelo
from ecocity.aprendizagem.perfil import PerfilDoJogador
from ecocity.csp.gerador import comecar
from ecocity.interface import guardada
from ecocity.interface.conversa import Conversa
from ecocity.interface.demonstracao import Demonstracao
from ecocity.interface.guardada import Guardada
from ecocity.interface.guia import Guia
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
from ecocity.nucleo.cenario import cenario_sorteado
from ecocity.nucleo.estado import Cidadao, Estado, estado_inicial
from ecocity.nucleo.estradas import casas_novas, contar_saidas, procurar_estrada
from ecocity.nucleo.eventos import activos, anunciados
from ecocity.nucleo.indicadores import Indicadores, combinar, indicadores
from ecocity.nucleo.mapa import Casa
from ecocity.nucleo.niveis import IDS, PIOR, RIO, Nivel, carregar_niveis
from ecocity.nucleo.regras import Perfil, Regras
from ecocity.nucleo.simulacao import FIM_DOS_TURNOS, receita
from ecocity.pesquisa.caminhos import PRIORIDADES, Pesquisa

HUMANO, RIVAL = 0, 1
DEMOLIR = "demolir"
POUPAR = "poupar"
PLANEAR = "planear"
KIANDA = "kianda"

AREAS = {
    "habitacao": "Habitação",
    "transportes": "Transportes",
    "agua": "Água",
    "energia": "Energia",
    "espacos_verdes": "Espaços verdes",
    "qualidade_vida": "Qualidade de vida",
}

# O que um objectivo pode pedir, além de um indicador.
METAS = AREAS | {RIO: "Rio", IDS: "IDS", PIOR: "Pior área"}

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
    registo: RegistoDecisao | None = None  # como decidiu; ``None`` se foi o humano
    accao: Accao = Poupar()


@dataclass(frozen=True)
class Nomes:
    """Como o ecrã chama às duas cidades."""

    titulos: tuple[str, str]
    curtos: tuple[str, str]
    distritos: tuple[str, str]
    na_frase: tuple[str, str]
    outro: str = "o rival"


CONTRA_O_RIVAL = Nomes(
    titulos=("A tua cidade", "Rival"),
    curtos=("Tu", "Rival"),
    distritos=("O teu distrito", "Distrito do rival"),
    na_frase=("a tua cidade", "a cidade do rival"),
)


EM_EQUIPA = Nomes(
    titulos=("A tua cidade", "Parceiro"),
    curtos=("Tu", "Parc."),
    distritos=("O teu distrito", "Distrito do parceiro"),
    na_frase=("a tua cidade", "a cidade do parceiro"),
    outro="o parceiro",
)


def _nomes_da_demonstracao(agentes: tuple[str, str]) -> Nomes:
    titulos = tuple(f"Cidade {j}: {AGENTES[a][0]}" for j, a in enumerate(agentes, 1))
    return Nomes(titulos, ("Cid. 1", "Cid. 2"), titulos, ("a cidade 1", "a cidade 2"))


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
class MetaVista:
    """Uma parte do objectivo do nível, como o ecrã a mostra."""

    area: str
    texto: str  # ``Rio 65``
    minimo: int
    valor: float
    cumprida: bool


@dataclass(frozen=True)
class Desfecho:
    titulo: str
    explicacao: str
    licao: str = ""


def _pensar(agente: Agente, estado: Estado) -> tuple[RegistoDecisao, Agente]:
    """Corre noutro processo. O agente volta, porque os sorteios que fez o mudaram."""
    return agente.decidir(estado), agente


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
    """Recebe pedidos do jogador e faz os agentes jogar. O humano é sempre a cidade 1.

    Com um ``executor``, os agentes pensam noutro processo e a janela não pára. Sem ele,
    pensam na altura de jogar, o que nos testes evita depender do tempo.
    """

    def __init__(
        self,
        regras: Regras,
        semente: int,
        atraso_rival_ms: int,
        rival: str = "aleatorio",
        executor: Executor | None = None,
        modelo: Modelo | None = None,
        perfil: PerfilDoJogador | None = None,
        pasta_do_estudo: Path | None = None,
        ficheiro_da_partida: Path | None = None,
    ):
        self.regras_do_jogo = regras  # as do jogo livre; cada nível muda algumas
        self.niveis = carregar_niveis(regras, NOMES_DOS_AGENTES)
        self.nivel: Nivel | None = None
        self.ficheiro_da_partida = ficheiro_da_partida
        self.guardada = guardada.ler(ficheiro_da_partida) if ficheiro_da_partida else None
        self.sons: list[str] = []  # o que aconteceu e se deve ouvir; quem os toca, esvazia
        self.semente = semente
        self.atraso_rival_ms = atraso_rival_ms
        self.ver_pesquisa = False
        self.rival = rival
        self.tamanho = guardada.NORMAL  # o da cidade, no jogo livre
        self.demo: Demonstracao | None = None
        self.modelo = modelo  # sem ele, joga-se na mesma: ninguém adivinha o estilo
        self.perfil = perfil or PerfilDoJogador()
        self.estudo: Estudo | None = None  # a partida com carta secreta, se for uma
        self.pasta_do_estudo = pasta_do_estudo  # sem ela, não se guarda nada
        self._executor = executor
        # Só com pressa é que se perde a garantia de repetir a partida: nos testes, nunca.
        self._max_ms = regras["minimax"]["prazo_ms"] if executor else inf
        self._comecar()

    def jogar_contra(self, rival: str, semente: int, tamanho: str = guardada.NORMAL) -> None:
        """Partida nova de uma pessoa contra um agente."""
        self.tamanho = tamanho
        self.demo, self.estudo, self.rival, self.semente = None, None, rival, semente
        self.nivel = None
        self._comecar()

    def jogar_nivel(self, nivel: str, semente: int) -> None:
        self.demo, self.estudo, self.semente = None, None, semente
        self.nivel = self.niveis[nivel]
        self.rival = self.nivel.rival
        self._comecar()

    def continuar(self) -> bool:
        """Volta à partida guardada, repetindo as jogadas. ``False`` se já não for possível."""
        partida, self.guardada = self.guardada, None
        if partida is None:
            return False
        conhecida = partida.nivel is None or partida.nivel in self.niveis
        if conhecida and partida.rival in NOMES_DOS_AGENTES:
            self.demo = self.estudo = None
            self.nivel = self.niveis.get(partida.nivel)
            self.rival, self.semente = partida.rival, partida.semente
            self.tamanho = partida.tamanho
            try:
                self._comecar(partida)
            except (AccaoIlegal, KeyError):
                pass  # as regras mudaram desde então
            else:
                self.guardada = partida
                return True
        self.nivel = None
        guardada.apagar(self.ficheiro_da_partida)
        self._comecar()
        return False

    def demonstrar(self, agentes: tuple[str, str], semente: int) -> None:
        """Partida nova entre dois agentes, com um começo sorteado pela semente."""
        self.demo, self.estudo, self.semente = Demonstracao(agentes), None, semente
        self.nivel = None
        self._comecar()

    def estudar(self, semente: int) -> None:
        """Partida com carta secreta, para quem aceitou. Aqui a IA não se adapta."""
        self.demo, self.nivel, self.semente = None, None, semente
        carta = estudo.tirar_carta(self.regras, Random(), self.pasta_do_estudo)
        self.estudo = Estudo(carta, carregar_base(self.regras_do_jogo), HUMANO)
        self._comecar()

    def _comecar(self, partida: Guardada | None = None) -> None:
        """Do princípio ou, com uma ``partida`` guardada, do ponto em que ela ficou."""
        jogo = self.regras_do_jogo
        livre = not (self.nivel or self.demo or self.estudo)
        if livre:  # só no jogo livre se escolhe o tamanho da cidade
            jogo = jogo.do_tamanho(self.tamanho)
        self.regras = self.nivel.preparar(jogo) if self.nivel else jogo
        self.base = carregar_base(self.regras)
        # As jogadas repetidas já contaram para o perfil verdadeiro.
        perfil = PerfilDoJogador(desafio=partida.desafio) if partida else self.perfil
        agentes = self.demo.agentes if self.demo else (None, self.adversario)
        self.acompanhamento: Acompanhamento | None = None
        if not self.demo and not self.estudo:
            self.acompanhamento = Acompanhamento(
                self.regras, self.base, HUMANO, self.modelo, perfil, self.nivel
            )
        modelo = self.modelo if self.acompanhamento else None
        self.presidentes = tuple(
            criar(agente, self.base, f"{self.semente}-{papel}", self._max_ms, modelo)
            if agente
            else None
            for agente, papel in zip(agentes, ("cidade 1", "rival"), strict=True)
        )
        self._ajustar_rival()
        self.nomes = _nomes_da_demonstracao(agentes) if self.demo else CONTRA_O_RIVAL
        if self.nivel and self.nivel.equipa:
            self.nomes = EM_EQUIPA
        self.guia = Guia() if self.nivel and self.nivel.guia else None
        self.kianda_usada = False
        self._pensamento: Future[tuple[RegistoDecisao, Agente]] | None = None
        if self.demo:
            self.demo.em_pausa = False
        self.jogadas: list[Jogada] = []
        self.escolha: str | None = None  # id de um edifício ou DEMOLIR
        self.aviso = ""
        self.novidade = ""  # quem saiu da tua cidade desde a tua última jogada
        self.seguido: Quem | None = None
        self.planeamento: Planeamento | None = None  # aberto pelo "Onde construir?"
        self.conversa: Conversa | None = None  # aberta pela Kianda
        self.ver_pesquisa = self.ver_estilo = False
        if self.demo:
            self._mudar(cenario_sorteado(self.regras, self.semente))
        elif self.nivel:
            segue = self.acompanhamento
            self.estilo_do_mundo = partida.estilo if partida else self._escolher_estilo()
            self._desafio = segue.desafio.valor
            estado, _ = comecar(
                jogo, self.nivel, self.estilo_do_mundo, self.base, self.semente, self._desafio
            )
            self._mudar(estado)
        else:
            self.estilo_do_mundo = self._escolher_estilo()
            self._desafio = self.acompanhamento.desafio.valor if self.acompanhamento else 0.0
            self._mudar(estado_inicial(self.regras))
        if partida:
            for accao in partida.accoes:
                self._jogar(accao, repetida=True)
            self.acompanhamento.perfil = self.perfil
            self.novidade = "Continuas onde ficaste."
        self.sons.clear()

    def _escolher_estilo(self) -> str:
        """O último de que a IA teve confiança. Quem é novo joga o mundo sem estilo."""
        estilo = self.perfil.estilo
        return estilo if estilo in self.regras["estilos"] else EQUILIBRADO

    def _guardar(self) -> None:
        """Depois de cada jogada. O estudo e as demonstrações não se guardam."""
        if self.ficheiro_da_partida is None or self.demo or self.estudo:
            return
        if self.acabou:
            self.guardada = None
            guardada.apagar(self.ficheiro_da_partida)
            return
        self.guardada = Guardada(
            self.semente,
            self.rival,
            self.nivel.id if self.nivel else None,
            self.estilo_do_mundo,
            self._desafio,
            tuple(j.accao for j in self.jogadas),
            self.tamanho,
        )
        guardada.guardar(self.guardada, self.ficheiro_da_partida)

    def _ajustar_rival(self) -> None:
        """O nível pode fixar a força. Senão, o desafio muda a do Minimax: só ele as tem."""
        rival = self.presidentes[RIVAL]
        if self.nivel and self.nivel.forca:
            if isinstance(rival, Minimax | Utilidade):
                rival.forca = Forca("nivel", "do nível", **self.nivel.forca)
            return
        if self.acompanhamento and type(rival) is Minimax:
            rival.forca = self.acompanhamento.desafio.forca

    def _mudar(self, estado: Estado) -> None:
        self.estado = estado
        self.resumos = (_resumir(estado, HUMANO), _resumir(estado, RIVAL))
        self.parecer = aconselhar(estado, HUMANO, self.base)
        self.espera_ms = self.demo.espera_ms if self.demo else self.atraso_rival_ms
        self.revista: int | None = None  # a decisão antiga que se está a rever
        if self.conversa and self.conversa.do_rival:
            self.conversa = None  # falava de uma cidade que já mudou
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
        self._ver_guia()
        legais = accoes_legais(estado)
        self.casas_legais: dict[str, set[Casa]] = defaultdict(set)
        for accao in legais:
            match accao:
                case Construir(tipo, casa):
                    self.casas_legais[tipo].add(casa)
                case Demolir(casa):
                    self.casas_legais[DEMOLIR].add(casa)
        self.saida = self._procurar_saida()

    def _procurar_saida(self) -> tuple[Casa, int] | None:
        """Se a tua rua ficou tapada, o edifício que abre mais casas ao sair, e quantas abre."""
        estado, ponte = self.estado, self.regras.mapa.entrada_da_ponte(HUMANO)
        if not self.vez_do_humano or contar_saidas(estado, HUMANO, ponte, 1):
            return None
        abertas, custos = {}, {}
        for casa, tipo in estado.do_jogador(HUMANO):
            edificio = self.regras.edificios[tipo]
            custos[casa] = (bool(edificio.moradores), edificio.custo)  # sem despejar ninguém
            restantes = {c: e for c, e in estado.edificios.items() if c != casa}
            sem_ele = replace(estado, edificios=restantes)
            abertas[casa] = contar_saidas(sem_ele, HUMANO, ponte)
        casa = min(abertas, key=lambda c: (-abertas[c], custos[c]), default=None)
        return (casa, abertas[casa]) if casa else None

    def _ver_guia(self) -> None:
        if self.guia:
            self.guia.actualizar(self)

    # Perguntas

    def contar_meus(self, tipo: str) -> int:
        return sum(t == tipo for _, t in self.estado.do_jogador(HUMANO))

    @property
    def objectivo(self) -> list[MetaVista]:
        """O que falta para passar o nível. Vazio no jogo livre."""
        if self.nivel is None:
            return []
        return [
            MetaVista(
                meta.area,
                f"{METAS[meta.area]} {meta.minimo}",
                meta.minimo,
                valor,
                round(valor, 1) >= meta.minimo,
            )
            for meta, valor in self.nivel.medir(self.estado, HUMANO)
        ]

    @property
    def passou(self) -> bool:
        return self.nivel is not None and self.nivel.passou(self.estado, HUMANO)

    @property
    def nivel_seguinte(self) -> str | None:
        """O nível a seguir a este, se este já estiver passado."""
        ids = list(self.niveis)
        if not self.passou or ids[-1] == self.nivel.id:
            return None
        return ids[ids.index(self.nivel.id) + 1]

    @property
    def avisos_de_eventos(self) -> list[str]:
        """O que está a acontecer e o que já foi anunciado."""
        if self.acabou:
            return []
        estado, tipos = self.estado, self.regras.eventos
        fins = {e.tipo: e.fim for e in estado.eventos if e.activo(estado.turno)}
        agora = [f"{t.nome}, até ao turno {fins[t.id]}: {t.texto}" for t in activos(estado)]
        depois = [
            f"No próximo turno: {tipos[e.tipo].nome}. {tipos[e.tipo].texto}"
            for e in anunciados(estado)
        ]
        return agora + depois

    @property
    def guia_a_vista(self) -> bool:
        """O guia ocupa o lugar do Raio-X até alguém o fechar."""
        return bool(self.guia) and not self.guia.fechado and self._painel_livre

    @property
    def adversario(self) -> str:
        """O agente contra quem a pessoa joga. No estudo é sempre o mesmo."""
        return estudo.ADVERSARIO if self.estudo else self.rival

    @property
    def acabou(self) -> bool:
        return self.estado.resultado is not None

    @property
    def vez_do_humano(self) -> bool:
        return not self.acabou and not self.demo and self.estado.jogador == HUMANO

    @property
    def decisoes(self) -> list[Jogada]:
        """As jogadas dos agentes, que são as que o Raio-X sabe explicar."""
        return [j for j in self.jogadas if j.registo]

    @property
    def vista(self) -> Jogada | None:
        """A jogada que o Raio-X mostra: a que se está a rever ou a última."""
        decisoes = self.decisoes
        if not decisoes:
            return None
        return decisoes[-1 if self.revista is None else self.revista]

    @property
    def estado_visto(self) -> Estado:
        """A cidade que o mapa mostra. Ao rever uma decisão, é a que o agente viu."""
        if self.revista is not None or (self.conversa and self.conversa.do_rival):
            return self.vista.registo.estado
        return self.estado

    @property
    def a_rever(self) -> bool:
        return self.estado_visto is not self.estado

    @property
    def raio_x_a_vista(self) -> bool:
        """Se nenhum outro painel ocupa o lugar do Raio-X."""
        return self._painel_livre and not self.guia_a_vista

    @property
    def algum_painel_aberto(self) -> bool:
        """Se há uma ficha, um plano, uma conversa ou uma decisão antiga para fechar."""
        return self.a_rever or not self._painel_livre

    @property
    def _painel_livre(self) -> bool:
        return not (
            self.seguido
            or self.planeamento
            or self.conversa
            or self.ver_pesquisa
            or self.ver_estilo
        )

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
        if self.a_rever:
            turno = self.vista.turno
            return f"A rever o turno {turno}: o mapa mostra a cidade antes desta jogada."
        if self.demo:
            return self._mensagem_da_demo(self.demo)
        if self.acabou:
            return "A partida acabou."
        if not self.vez_do_humano:
            return f"Agora joga {self.nomes.outro}…"
        if self.planeamento:
            return self._mensagem_do_plano(self.planeamento)
        if self.escolha == DEMOLIR:
            return "Clica num edifício teu para o demolir. Botão direito cancela."
        if self.escolha:
            nome = self.regras.edificios[self.escolha].nome
            return f"{nome}: clica numa casa em destaque. Botão direito cancela."
        if self.saida:
            casa, abertas = self.saida
            nome = self.regras.edificios[self.estado.edificios[casa].tipo].nome
            livres = "1 casa" if abertas == 1 else f"{abertas} casas"
            return f"Rua tapada: não há onde construir. Demolir {nome} em {casa} abre {livres}."
        if self.novidade:
            return f"{self.novidade} É a tua vez."
        return "É a tua vez. Escolhe um edifício em baixo, ou poupa."

    def _mensagem_da_demo(self, demo: Demonstracao) -> str:
        if self.acabou:
            return "A partida acabou. As setas do teclado mostram as decisões tomadas."
        if demo.em_pausa:
            return "Em pausa. Espaço continua. As setas mostram as decisões, e a direita joga."
        return f"Agora joga: {self.nomes.titulos[self.estado.jogador]}."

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
        texto = f"{base} moedas"
        if obra.custo != base:
            texto = f"{base} + {obra.custo - base} de estrada = {obra.custo} moedas"
        if not contar_saidas(self.estado, HUMANO, casa, 1):
            texto += ". Cuidado: tapa a última saída da tua rua"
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

    @property
    def ganhou(self) -> bool:
        """Se há razão para festa: passou-se o nível ou venceu-se o jogo livre."""
        if self.nivel:
            return self.acabou and self.passou
        resultado = self.estado.resultado
        return bool(resultado and not self.demo and resultado.vencedor == HUMANO)

    def desfecho(self) -> Desfecho | None:
        resultado = self.estado.resultado
        if resultado is None:
            return None
        nomes = ("Ganhaste!", "Ganhou o rival")
        cidades = ("A tua cidade", "O rival")
        if self.demo:
            nomes = tuple(f"Ganhou a {t[0].lower()}{t[1:]}" for t in self.nomes.titulos)
            cidades = ("A cidade 1", "A cidade 2")
        titulo = "Empate" if resultado.vencedor is None else nomes[resultado.vencedor]
        limite = self.regras["economia"]["turnos_falencia"]
        if self.estado.rio <= 0:
            return Desfecho("Perderam as duas cidades", "A poluição matou o rio que partilhavam.")
        if any(c.turnos_negativos >= limite for c in self.estado.cidades):
            if resultado.vencedor is None:
                titulo, quem = "Ninguém ganhou", "As duas cidades foram à falência"
            else:
                quem = f"{cidades[1 - resultado.vencedor]} foi à falência"
            texto = f"{quem}: {limite} turnos seguidos com saldo negativo."
            return self._desfecho_do_nivel(titulo, texto)
        return self._desfecho_do_nivel(titulo, "Fim dos turnos: ganha a cidade com o maior IDS.")

    def _desfecho_do_nivel(self, titulo: str, texto: str) -> Desfecho:
        """Num nível, diz se se passou e o que ele queria ensinar."""
        nivel = self.nivel
        if nivel is None:
            return Desfecho(titulo, texto)
        venceu = self.estado.resultado.vencedor == HUMANO
        if self.passou:
            titulo = "Salvaram o rio!" if nivel.equipa else f"{nivel.nome}: passaste!"
            texto = "Vocês cumpriram" if nivel.equipa else "Venceste e cumpriste"
            texto += " o objectivo."
        elif nivel.equipa:
            titulo = "Ainda não foi desta"
            if self.estado.resultado.motivo == FIM_DOS_TURNOS:
                texto = "A equipa não chegou ao objectivo. Conta a cidade mais fraca."
        elif venceu:
            titulo, texto = "Quase!", "Venceste, mas falta cumprir o objectivo do nível."
        elif all(m.cumprida for m in self.objectivo):
            texto = "Cumpriste o objectivo, mas o rival acabou com um IDS maior."
        return Desfecho(titulo, texto, nivel.licao)

    # Pedidos

    def _fechar_paineis(self) -> None:
        """A ficha, o plano, a Kianda e a pesquisa usam o mesmo espaço: só um de cada vez."""
        self.seguido = self.planeamento = self.conversa = self.revista = None
        self.ver_pesquisa = self.ver_estilo = False

    def ver_agora(self) -> None:
        """Deixa de rever: o mapa volta a mostrar a cidade como está."""
        self.revista = None
        if self.conversa and self.conversa.do_rival:
            self.conversa = None

    def escolher(self, escolha: str) -> None:
        """Clique no menu. ``POUPAR`` joga logo; o resto espera por uma casa."""
        if not self.vez_do_humano:
            return
        self.cancelar()
        self.ver_agora()
        try:
            self._fazer_escolha(escolha)
        finally:
            self._ver_guia()

    def _fazer_escolha(self, escolha: str) -> None:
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
            self._recusar(self._porque_indisponivel(escolha))

    def _recusar(self, aviso: str) -> None:
        self.aviso = aviso
        self.sons.append("recusa")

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
        if self.demo:
            return
        ver = not self.ver_pesquisa
        self._fechar_paineis()
        self.ver_pesquisa = ver

    def alternar_estilo(self) -> None:
        """Mostra ou esconde o que a IA pensa de ti, ou a carta do estudo."""
        if self.demo:
            return
        ver = not self.ver_estilo
        self._fechar_paineis()
        self.ver_estilo = ver

    def alternar_plano(self) -> None:
        """Abre ou fecha o "Onde construir?". Não muda a partida."""
        if self.demo:
            return
        self.cancelar()
        abrir = not self.planeamento and not self.acabou
        self._fechar_paineis()
        if abrir:
            self.planeamento = Planeamento(self.estado, HUMANO)

    def alternar_kianda(self) -> None:
        """Abre ou fecha a conversa com a Kianda. Não muda a partida."""
        if self.demo:
            return
        aberta = self.conversa and not self.conversa.do_rival
        abrir = not aberta and not self.acabou
        self._fechar_paineis()
        if abrir:
            self.conversa = Conversa(self.parecer)
            self.kianda_usada = True
            self._ver_guia()

    def fechar_guia(self) -> None:
        self.guia.fechado = True

    def recuar_kianda(self) -> None:
        """Volta um "Porquê?" atrás. Se já estava na lista, fecha a conversa."""
        if self.conversa and not self.conversa.recuar():
            self.conversa = None

    # Rever decisões

    def recuar_decisao(self) -> None:
        """Mostra a decisão anterior, com a cidade como estava antes dela."""
        quantas = len(self.decisoes)
        if not quantas:
            return
        antes = quantas if self.revista is None else self.revista
        self._rever(max(0, antes - 1))

    def avancar_decisao(self) -> bool:
        """Mostra a decisão seguinte. Depois da última, volta ao presente."""
        if self.revista is None:
            return False
        seguinte = self.revista + 1
        self._rever(seguinte if seguinte < len(self.decisoes) else None)
        return True

    def _rever(self, i: int | None) -> None:
        self.cancelar()
        self._fechar_paineis()
        self._pausar()
        self.revista = i

    def explicar_decisao(self) -> None:
        """Abre a lógica que levou à jogada do Raio-X."""
        registo = self.vista.registo if self.vista else None
        if registo is None or registo.parecer is None:
            return
        eu, nomes = registo.estado.jogador, self.nomes.na_frase
        parecer = replace(registo.parecer, cidades=(nomes[eu], nomes[1 - eu]))
        revista = self.revista
        self.cancelar()
        self._fechar_paineis()
        self._pausar()
        self.revista = revista
        self.conversa = Conversa(parecer, do_rival=True)
        if registo.conselho:
            self.conversa.abrir_facto(registo.conselho.factos[0])

    # Demonstração

    def _pausar(self) -> None:
        if self.demo:
            self.demo.em_pausa = True
            self.espera_ms = self.demo.espera_ms  # sem isto, ainda saía mais uma jogada

    def alternar_pausa(self) -> None:
        if not self.demo or self.acabou:
            return
        if self.demo.em_pausa:
            self.ver_agora()
            self.demo.em_pausa = False
        else:
            self._pausar()

    def uma_jogada(self) -> None:
        """Faz uma só jogada, logo que o agente a tenha pensado, e fica em pausa."""
        if self.demo and not self.acabou:
            self.ver_agora()
            self._pausar()
            self.espera_ms = 0

    def mudar_velocidade(self, velocidade: str) -> None:
        if self.demo:
            self.demo.velocidade = velocidade
            self.espera_ms = min(self.espera_ms, self.demo.espera_ms)

    def repetir(self) -> None:
        """A mesma partida desde o começo. O desafio continua onde estava."""
        self._comecar()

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
        if self.a_rever:
            self.ver_agora()
            return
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
            self._recusar(f"{erro}.")

    def passar_tempo(self, ms: int) -> None:
        """Faz o agente que tem a vez jogar, quando a espera acaba e ele já decidiu."""
        if self.acabou or self.vez_do_humano:
            return
        if self._executor and self._pensamento is None:
            agente = self.presidentes[self.estado.jogador]
            self._pensamento = self._executor.submit(_pensar, agente, self.estado)
        if not (self.demo and self.demo.em_pausa):
            self.espera_ms -= ms
        if self.espera_ms <= 0 and (registo := self._decisao()):
            self._jogar(registo.accao, registo)

    @property
    def noutro_processo(self) -> bool:
        return self._executor is not None

    def _decisao(self) -> RegistoDecisao | None:
        """O que o agente decidiu, ou ``None`` se ainda está a pensar."""
        if self._executor is None:
            return self.presidentes[self.estado.jogador].decidir(self.estado)
        if not self._pensamento.done():
            return None
        try:
            registo, agente = self._pensamento.result()
        except BrokenExecutor:
            # O outro processo morreu. O jogo continua, com pausas pequenas.
            self._executor = self._pensamento = None
            return self._decisao()
        agentes = list(self.presidentes)
        agentes[self.estado.jogador] = agente
        self.presidentes = tuple(agentes)
        return registo

    def recomecar(self) -> None:
        """Partida nova, com a semente seguinte para o rival jogar de outra forma.

        Depois do estudo volta às partidas normais: o consentimento era só para aquela.
        """
        self.estudo = None
        self.semente += 1
        self._comecar()

    def _jogar(
        self, accao: Accao, registo: RegistoDecisao | None = None, repetida: bool = False
    ) -> None:
        """``repetida``: vem de uma partida guardada, por isso não se volta a guardar."""
        antes = self.estado
        depois = aplicar_accao(antes, accao)  # se for ilegal, nada mudou
        texto, casa = self._descrever(antes, accao)
        self.jogadas.append(Jogada(antes.turno, antes.jogador, texto, casa, registo, accao))
        self._pensamento = None
        self.cancelar()
        if antes.jogador == HUMANO:
            self.novidade = ""
        for agente in self.presidentes:
            if agente:
                agente.observar(antes, accao, depois)
        if not self.demo:
            self.novidade = self._quem_saiu(antes, depois) or self.novidade
        if self.acompanhamento:
            self.acompanhamento.observar(antes, accao, depois)
            self._ajustar_rival()
            if antes.jogador == RIVAL:
                self.novidade = self._novidade_da_missao() or self.novidade
        if self.estudo:
            self.estudo.observar(antes, accao, depois)
            if depois.resultado and self.pasta_do_estudo:
                self.estudo.guardar(self.pasta_do_estudo)
        self._mudar(depois)
        if not repetida:
            self._ouvir(accao, antes)
            self._guardar()

    def _ouvir(self, accao: Accao, antes: Estado) -> None:
        """Os sons desta jogada. Cada um repete algo que já se vê no ecrã."""
        if resultado := self.estado.resultado:
            bom = self.passou if self.nivel else resultado.vencedor == HUMANO
            self.sons.append("vitoria" if bom or self.demo else "derrota")
            return
        self.sons.append({Construir: "construir", Demolir: "demolir"}.get(type(accao), "poupar"))
        segue = self.acompanhamento
        if segue and antes.jogador == RIVAL and segue.acabou_agora and segue.acabou_agora[1]:
            self.sons.append("missao")
        if antes.turno != self.estado.turno and anunciados(self.estado):
            self.sons.append("evento")

    def _novidade_da_missao(self) -> str:
        """O que aconteceu à missão neste turno. Uma nova só se anuncia se nada mais houver."""
        segue = self.acompanhamento
        if segue.acabou_agora:
            missao, cumprida = segue.acabou_agora
            if cumprida:
                return f"Missão cumprida: {AREAS[missao.area]} a {missao.alvo}. Uma estrela!"
            return f"O prazo da missão acabou: {AREAS[missao.area]} não chegou a {missao.alvo}."
        missao = segue.missao
        nova = missao and missao.prazo - self.estado.turno == self.regras["missoes"]["turnos"]
        if nova and not self.novidade:
            return f"Missão nova: {AREAS[missao.area]} a {missao.alvo}."
        return ""

    def _descrever(self, estado: Estado, accao: Accao) -> tuple[str, Casa | None]:
        match accao:
            case Construir(tipo, casa):
                return f"Construiu {self.regras.edificios[tipo].nome}", casa
            case Demolir(casa):
                nome = self.regras.edificios[estado.edificios[casa].tipo].nome
                return f"Demoliu {nome}", casa
            case _:
                return "Poupou", None
