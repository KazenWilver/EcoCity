"""O que se abre por cima do jogo sem o mudar: painéis, revisão de jogadas e pausa."""

from dataclasses import replace

from ecocity.interface import calor
from ecocity.interface.conversa import Conversa
from ecocity.interface.fichas import CONSELHEIRO, HUMANO
from ecocity.interface.planeamento import Planeamento


class Abertos:
    """A parte de ``Sessao`` que só muda o que se vê."""

    def _fechar_paineis(self) -> None:
        """A ficha, o plano, o Willfredy e a pesquisa usam o mesmo espaço: só um de cada vez."""
        self.seguido = self.planeamento = self.conversa = self.revista = None
        self.ver_pesquisa = self.ver_estilo = False

    def ver_agora(self) -> None:
        """Deixa de rever: o mapa volta a mostrar a cidade como está."""
        self.revista = None
        if self.conversa and self.conversa.do_rival:
            self.conversa = None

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

    def alternar_conselheiro(self) -> None:
        """Abre ou fecha a conversa com o Willfredy. Não muda a partida."""
        if self.demo:
            return
        aberta = self.conversa and not self.conversa.do_rival
        abrir = not aberta and not self.acabou
        self._fechar_paineis()
        if abrir:
            self.conversa = Conversa(self.parecer)
            # Quem segue o guia do primeiro nível não perde a estrela por isso.
            pedido = self.guia and not self.guia.fechado and self.guia.passo.botao == CONSELHEIRO
            self.com_ajuda = self.com_ajuda or not pedido
            self.conselheiro_usado = True
            self._ver_guia()

    def alternar_calor(self, qual: str | None = None) -> None:
        """Abre ou fecha um mapa de calor. Sem dizer qual, passa ao seguinte."""
        if qual is None:
            todos = [None, *calor.MAPAS]
            qual = todos[(todos.index(self.mapa_de_calor) + 1) % len(todos)]
        elif qual == self.mapa_de_calor:
            qual = None
        self.mapa_de_calor = qual
        self._ver_calor()

    def fechar_guia(self) -> None:
        self.guia.fechado = True

    def recuar_conselheiro(self) -> None:
        """Volta um "Porquê?" atrás. Se já estava na lista, fecha a conversa."""
        if self.conversa and not self.conversa.recuar():
            self.conversa = None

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
