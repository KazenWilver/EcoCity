"""Partida em curso vista pela interface. Não usa Pygame, por isso testa-se sem janela."""

from collections import defaultdict
from concurrent.futures import BrokenExecutor, Executor, Future
from dataclasses import replace
from math import inf
from pathlib import Path
from random import Random

from ecocity.agentes.cidadao import Opcao, bairros
from ecocity.agentes.estilos import EQUILIBRADO
from ecocity.agentes.presidentes import NOMES as NOMES_DOS_AGENTES
from ecocity.agentes.presidentes import criar
from ecocity.agentes.registo import Agente, RegistoDecisao
from ecocity.agentes.rival import Minimax, Utilidade
from ecocity.aprendizagem import estudo
from ecocity.aprendizagem.acompanhamento import Acompanhamento
from ecocity.aprendizagem.desafio import Forca, ler_forcas
from ecocity.aprendizagem.estudo import Estudo
from ecocity.aprendizagem.modelo import Modelo
from ecocity.aprendizagem.perfil import PerfilDoJogador
from ecocity.csp.gerador import comecar
from ecocity.interface import balanco, calor, guardada, mensagens, previsoes
from ecocity.interface.abertos import Abertos
from ecocity.interface.balanco import Efeito
from ecocity.interface.conversa import Conversa
from ecocity.interface.demonstracao import Demonstracao
from ecocity.interface.fichas import (
    CONSELHEIRO,
    DEMOLIR,
    HUMANO,
    MELHORAR,
    NO_QUE_HA,
    PLANEAR,
    POUPAR,
    RIVAL,
    Desfecho,
    Ficha,
    Jogada,
    Medida,
    MetaVista,
    Previsao,
    Quem,
    resumir,
)
from ecocity.interface.guardada import Guardada
from ecocity.interface.guia import Guia
from ecocity.interface.livre import ADAPTATIVA, FORCAS, JogoLivre
from ecocity.interface.nomes import CONTRA_O_RIVAL, EM_EQUIPA, METAS, NOMES, nomes_da_demonstracao
from ecocity.interface.planeamento import Planeamento
from ecocity.logica.conhecimento import carregar_base
from ecocity.logica.conselheiro import aconselhar
from ecocity.nucleo.accoes import (
    Accao,
    AccaoIlegal,
    Construir,
    Demolir,
    Melhorar,
    Poupar,
    accoes_legais,
    aplicar_accao,
)
from ecocity.nucleo.cenario import cenario_sorteado
from ecocity.nucleo.estado import Cidadao, Estado, estado_inicial
from ecocity.nucleo.eventos import anunciados
from ecocity.nucleo.mapa import Casa
from ecocity.nucleo.niveis import Nivel, carregar_niveis
from ecocity.nucleo.regras import Regras

FOLGA = 10  # pontos acima do pedido, em todas as metas, para a segunda estrela


def _pensar(agente: Agente, estado: Estado) -> tuple[RegistoDecisao, Agente]:
    """Corre noutro processo. O agente volta, porque os sorteios que fez o mudaram."""
    return agente.decidir(estado), agente


class Sessao(Abertos):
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
        self.livre = JogoLivre()  # o que se escolheu para as partidas sem nível
        self.demo: Demonstracao | None = None
        self.modelo = modelo  # sem ele, joga-se na mesma: ninguém adivinha o estilo
        self.perfil = perfil or PerfilDoJogador()
        self.estudo: Estudo | None = None  # a partida com carta secreta, se for uma
        self.pasta_do_estudo = pasta_do_estudo  # sem ela, não se guarda nada
        self.mapa_de_calor: str | None = None  # AR, AGUA ou TRANSPORTES
        self._executor = executor
        # Só com pressa é que se perde a garantia de repetir a partida: nos testes, nunca.
        self._max_ms = regras["minimax"]["prazo_ms"] if executor else inf
        self._comecar()

    def jogar_contra(self, rival: str, semente: int, livre: JogoLivre | None = None) -> None:
        """Partida nova de uma pessoa contra um agente."""
        self.livre = livre or JogoLivre()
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
        conhecida = conhecida and partida.livre.valido(self.regras_do_jogo)
        if conhecida and partida.rival in NOMES_DOS_AGENTES:
            self.demo = self.estudo = None
            self.nivel = self.niveis.get(partida.nivel)
            self.rival, self.semente = partida.rival, partida.semente
            self.livre = partida.livre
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
        if self.e_livre:
            jogo = self.livre.preparar(jogo)
        self.regras = self.nivel.preparar(jogo) if self.nivel else jogo
        self.base = carregar_base(self.regras)
        # As jogadas repetidas já contaram para o perfil verdadeiro.
        perfil = PerfilDoJogador(desafio=partida.desafio) if partida else self.perfil
        agentes = self.demo.agentes if self.demo else (None, self.adversario)
        self.acompanhamento: Acompanhamento | None = None
        if not self.demo and not self.estudo:
            self.acompanhamento = Acompanhamento(
                self.regras, self.base, HUMANO, self.modelo, perfil, self.nivel, self.rival_adapta
            )
        modelo = self.modelo if self.acompanhamento else None
        self.presidentes = tuple(
            criar(agente, self.base, f"{self.semente}-{papel}", self._max_ms, modelo)
            if agente
            else None
            for agente, papel in zip(agentes, ("cidade 1", "rival"), strict=True)
        )
        self._ajustar_rival()
        self.nomes = nomes_da_demonstracao(agentes) if self.demo else CONTRA_O_RIVAL
        if self.nivel and self.nivel.equipa:
            self.nomes = EM_EQUIPA
        self.guia = Guia() if self.nivel and self.nivel.guia else None
        self.conselheiro_usado = False
        self.com_ajuda = bool(partida and partida.com_ajuda)  # tira a terceira estrela
        self.historia: list[tuple[float, float]] = []  # o IDS das duas no fim de cada turno
        self.efeitos: list[Efeito] = []  # o que mudou cada jogada
        self._pensamento: Future[tuple[RegistoDecisao, Agente]] | None = None
        if self.demo:
            self.demo.em_pausa = False
        self.jogadas: list[Jogada] = []
        self.escolha: str | None = None  # id de um edifício, MELHORAR ou DEMOLIR
        self.aviso = ""
        self.novidade = ""  # quem saiu da tua cidade desde a tua última jogada
        self.seguido: Quem | None = None
        self.planeamento: Planeamento | None = None  # aberto pelo "Onde construir?"
        self.conversa: Conversa | None = None  # aberta pelo Willfredy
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
            estado = estado_inicial(self.regras)
            if self.e_livre:
                agenda = self.livre.agenda(self.regras, self.semente)
                estado = replace(estado, eventos=agenda)
            self._mudar(estado)
        self._contar_turno()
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
            self.livre,
            self.com_ajuda,
        )
        guardada.guardar(self.guardada, self.ficheiro_da_partida)

    def _ajustar_rival(self) -> None:
        """O nível pode fixar a força. Senão, o desafio muda a do Minimax: só ele as tem."""
        rival = self.presidentes[RIVAL]
        if self.nivel and self.nivel.forca:
            if isinstance(rival, Minimax | Utilidade):
                rival.forca = Forca("nivel", "do nível", **self.nivel.forca)
            return
        if self.e_livre and (id_ := FORCAS[self.livre.dificuldade]):
            if type(rival) in (Minimax, Utilidade):
                rival.forca = next(f for f in ler_forcas(self.regras) if f.id == id_)
            return
        if self.acompanhamento and type(rival) is Minimax:
            rival.forca = self.acompanhamento.desafio.forca

    def _contar_turno(self) -> None:
        self.historia.append((self.resumos[HUMANO].ids, self.resumos[RIVAL].ids))

    def _dar_estrelas(self) -> None:
        """No fim de um nível passado: guarda as estrelas e o IDS, se forem os melhores."""
        if self.passou:
            ids = self.resumos[HUMANO].ids
            self.perfil.registar(self.nivel.id, sum(self.estrelas), ids)
            self.perfil.guardar()

    def _mudar(self, estado: Estado) -> None:
        self.estado = estado
        self.resumos = (resumir(estado, HUMANO), resumir(estado, RIVAL))
        self.parecer = aconselhar(estado, HUMANO, self.base)
        self.animo = calor.animo(estado)  # a satisfação em cada habitação
        self._ver_calor()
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
                case Melhorar(casa):
                    self.casas_legais[MELHORAR].add(casa)
                case Demolir(casa):
                    self.casas_legais[DEMOLIR].add(casa)
        self.saida = previsoes.procurar_saida(self)

    def _ver_calor(self) -> None:
        qual = self.mapa_de_calor
        self.calor = calor.valores(self.estado, qual) if qual else {}
        self.passagens = calor.passagens(self.estado) if qual == calor.TRANSPORTES else {}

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
    def e_livre(self) -> bool:
        return not (self.nivel or self.demo or self.estudo)

    @property
    def estrelas(self) -> tuple[bool, bool, bool]:
        """Passar o nível, passá-lo com folga e passá-lo sem pedir conselhos."""
        if not self.passou:
            return (False, False, False)
        folga = all(m.valor >= min(100, m.minimo + FOLGA) for m in self.objectivo)
        return (True, folga, not self.com_ajuda)

    @property
    def nivel_seguinte(self) -> str | None:
        """O nível a seguir a este, se este já estiver passado."""
        ids = list(self.niveis)
        if not self.passou or ids[-1] == self.nivel.id:
            return None
        return ids[ids.index(self.nivel.id) + 1]

    @property
    def avisos_de_eventos(self) -> list[str]:
        return mensagens.avisos_de_eventos(self)

    @property
    def guia_a_vista(self) -> bool:
        """O guia ocupa o lugar do Raio-X até alguém o fechar."""
        return bool(self.guia) and not self.guia.fechado and self._painel_livre

    @property
    def adversario(self) -> str:
        """O agente contra quem a pessoa joga. No estudo é sempre o mesmo."""
        return estudo.ADVERSARIO if self.estudo else self.rival

    @property
    def rival_adapta(self) -> bool:
        """Se o rival muda de força a meio da partida. Só o Minimax muda, se o nível deixar."""
        fixa = self.nivel is not None and bool(self.nivel.forca)
        fixa = fixa or (self.e_livre and self.livre.dificuldade != ADAPTATIVA)
        return self.adversario == "minimax" and not fixa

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
        if escolha in (POUPAR, PLANEAR, CONSELHEIRO):
            return True
        if self.planeamento and escolha not in NO_QUE_HA:
            return not self.planeamento.cheio
        return bool(self.casas_legais.get(escolha))

    @property
    def mensagem(self) -> str:
        """Diz sempre ao jogador o que pode fazer a seguir."""
        return mensagens.mensagem(self)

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

    def prever(self, casa: Casa) -> Previsao | None:
        """Custo ou motivo de recusa da escolha actual nesta casa."""
        if not self.vez_do_humano or self.escolha is None:
            return None
        if casa not in self._previsoes:
            self._previsoes[casa] = previsoes.prever(self, casa)
        return self._previsoes[casa]

    def comparar_algoritmos(self, casa: Casa) -> list[Medida]:
        """Os cinco algoritmos na mesma casa. Vazia se dali não se chega à ponte."""
        if casa not in self._medidas:
            self._medidas[casa] = previsoes.medir(self, casa)
        return self._medidas[casa]

    @property
    def ganhou(self) -> bool:
        """Se há razão para festa: passou-se o nível ou venceu-se o jogo livre."""
        if self.nivel:
            return self.acabou and self.passou
        resultado = self.estado.resultado
        return bool(resultado and not self.demo and resultado.vencedor == HUMANO)

    def desfecho(self) -> Desfecho | None:
        return mensagens.desfecho(self)

    # Pedidos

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
        elif escolha == CONSELHEIRO:
            self.alternar_conselheiro()
        elif self.planeamento and escolha not in NO_QUE_HA:
            self._juntar_ao_plano(self.planeamento, escolha)
        elif self.disponivel(escolha):
            self.planeamento = None
            self.escolha = escolha
        else:
            self._recusar(mensagens.porque_indisponivel(self, escolha))

    def _recusar(self, aviso: str) -> None:
        self.aviso = aviso
        self.sons.append("recusa")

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
        accao = {MELHORAR: Melhorar, DEMOLIR: Demolir}.get(self.escolha)
        accao = accao(casa) if accao else Construir(self.escolha, casa)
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
        texto, casa = mensagens.descrever(self, antes, accao)
        self.jogadas.append(Jogada(antes.turno, antes.jogador, texto, casa, registo, accao))
        self._pensamento = None
        self.cancelar()
        if antes.jogador == HUMANO:
            self.novidade = ""
        for agente in self.presidentes:
            if agente:
                agente.observar(antes, accao, depois)
        if not self.demo:
            self.novidade = mensagens.quem_saiu(self, antes, depois) or self.novidade
        if self.acompanhamento:
            self.acompanhamento.observar(antes, accao, depois)
            self._ajustar_rival()
            if antes.jogador == RIVAL:
                self.novidade = mensagens.novidade_da_missao(self) or self.novidade
        if self.estudo:
            self.estudo.observar(antes, accao, depois)
            if depois.resultado and self.pasta_do_estudo:
                self.estudo.guardar(self.pasta_do_estudo)
        if efeito := balanco.medir(antes, accao, texto, casa):
            self.efeitos.append(efeito)
        self._mudar(depois)
        if antes.jogador == RIVAL:
            self._contar_turno()
        if not repetida:
            if self.acabou:
                self._dar_estrelas()
            self._ouvir(accao, antes)
            self._guardar()

    def _ouvir(self, accao: Accao, antes: Estado) -> None:
        """Os sons desta jogada. Cada um repete algo que já se vê no ecrã."""
        if resultado := self.estado.resultado:
            bom = self.passou if self.nivel else resultado.vencedor == HUMANO
            self.sons.append("vitoria" if bom or self.demo else "derrota")
            return
        som = {Construir: "construir", Melhorar: "construir", Demolir: "demolir"}
        self.sons.append(som.get(type(accao), "poupar"))
        segue = self.acompanhamento
        if segue and antes.jogador == RIVAL and segue.acabou_agora and segue.acabou_agora[1]:
            self.sons.append("missao")
        if antes.turno != self.estado.turno and anunciados(self.estado):
            self.sons.append("evento")
