"""O que faz cada clique, da janela mais à frente para o mapa."""

from ecocity.interface import (
    calor,
    comandos,
    conselheiro,
    inicio,
    janelas,
    opcoes,
)
from ecocity.interface.conversa import POR_PAGINA, Conversa
from ecocity.interface.disposicao import (
    AJUDA,
    ANTERIOR,
    ESTILO,
    FECHAR_GUIA,
    INICIO,
    PESQUISA,
    PORQUE,
    PROXIMA,
    RAIO_X,
    SEGUINTE,
    linha_do_conselho,
    linha_do_indicador,
    linha_do_plano,
)
from ecocity.interface.nomes import AREAS

CONSENTIMENTO, CARTA = "consentimento", "carta"


class Cliques:
    """A parte de ``App`` que responde aos cliques."""

    def _clicar(self, posicao: tuple[int, int]) -> None:
        if self.janela_do_estudo:
            self._clicar_no_estudo(posicao)
            return
        if self.opcoes_abertas:
            match opcoes.botao_em(posicao):
                case (opcoes.FECHAR,):
                    self.opcoes_abertas = False
                case (nome, passo):
                    self._mudar_opcao(nome, passo)
            return
        if self.ajuda_aberta:
            if janelas.botao_em(janelas.BOTOES_AJUDA, posicao):
                self._mudar_ajuda(False)
            return
        if self.inicio_aberto:
            if botao := inicio.botao_em(posicao, self.escolhas.separador):
                self._clicar_no_inicio(botao)
            return
        if self.nivel_aberto:
            if janelas.botao_em(janelas.BOTOES_NIVEL, posicao):
                self.nivel_aberto = False
            return
        if self.pausa_aberta:
            self._clicar_na_pausa(posicao)
            return
        if self._fim_a_vista:
            match janelas.botao_em(janelas.botoes_do_fim(self.sessao), posicao):
                case janelas.SEGUINTE:
                    self._jogar_nivel(self.sessao.nivel_seguinte, self.sessao.semente)
                case janelas.RECOMECAR:
                    self._avisar_espera(self.sessao.nivel and self.sessao.nivel.id)
                    self.sessao.recomecar()
                    self._limpar()
                case janelas.REVER:
                    self.fim_fechado = True
                    self.sessao.recuar_decisao()
                case janelas.INICIO:
                    self._abrir_inicio()
            return
        if AJUDA.collidepoint(posicao):
            self._mudar_ajuda(True)
        elif INICIO.collidepoint(posicao):
            self.pausa_aberta = True
        elif self._clicar_na_vista(posicao):
            pass
        elif self.sessao.guia_a_vista and FECHAR_GUIA.collidepoint(posicao):
            self.sessao.fechar_guia()
        elif not self.sessao.demo and ESTILO.collidepoint(posicao):
            self.sessao.alternar_estilo()
        elif self.paineis and (qual := calor.DO_INDICADOR.get(self._indicador_em(posicao))):
            self.sessao.alternar_calor(qual)
        elif self.sessao.raio_x_a_vista and ANTERIOR.collidepoint(posicao):
            self.sessao.recuar_decisao()
        elif self.sessao.raio_x_a_vista and PROXIMA.collidepoint(posicao):
            self.sessao.avancar_decisao()
        elif self.sessao.raio_x_a_vista and PORQUE.collidepoint(posicao):
            self.sessao.explicar_decisao()
        elif PESQUISA.collidepoint(posicao) and not self.sessao.guia_a_vista:
            if self.sessao.seguido:
                self.sessao.seguir(None)
            elif self.sessao.planeamento:
                self.sessao.alternar_plano()
            elif self.sessao.conversa:
                self.sessao.recuar_conselheiro()
            elif self.sessao.ver_estilo:
                self.sessao.alternar_estilo()
            else:
                self.sessao.alternar_pesquisa()
        elif self.sessao.demo and (botao := comandos.botao_em(posicao)):
            comandos.carregar_em(self.sessao, botao)
            self.fim_fechado = self.sessao.acabou
        elif escolha := self._botao_do_menu(posicao):
            self.sessao.escolher(escolha)
        elif (i := self._linha_do_plano_em(posicao)) is not None:
            self.sessao.planeamento.focar(i)
        elif self.sessao.conversa and RAIO_X.collidepoint(posicao):
            self._clicar_no_conselheiro(self.sessao.conversa, posicao)
        elif not self.disposicao.tapado(posicao):
            self._agarrado = posicao  # decide-se ao largar

    def _clicar_no_estudo(self, posicao: tuple[int, int]) -> None:
        """Só se começa a gravar depois de a pessoa aceitar."""
        if self.janela_do_estudo == CARTA:
            if janelas.botao_em(janelas.BOTOES_CARTA, posicao):
                self.janela_do_estudo = None
            return
        match janelas.botao_em(janelas.BOTOES_CONSENTIMENTO, posicao):
            case janelas.ACEITAR:
                self.sessao.estudar(self.escolhas.semente)
                self.janela_do_estudo = CARTA
                self.ajuda_aberta = not self.ajuda_lida
                self._entrar_no_jogo()
            case janelas.RECUSAR:
                self.janela_do_estudo = None

    def _clicar_na_pausa(self, posicao: tuple[int, int]) -> None:
        match janelas.botao_em(janelas.BOTOES_PAUSA, posicao):
            case janelas.CONTINUAR:
                self.pausa_aberta = False
            case janelas.RECOMECAR:
                self._avisar_espera(self.sessao.nivel and self.sessao.nivel.id)
                self.sessao.repetir()
                self._limpar()
                self.pausa_aberta = False
            case janelas.OPCOES:
                self.opcoes_abertas = True
            case janelas.INICIO:
                self._abrir_inicio()
            case janelas.SAIR:
                self.correr = False

    def _clicar_no_mapa(self, posicao: tuple[int, int]) -> None:
        if quem := self._cidadao_em(posicao):
            self.sessao.seguir(quem)
        elif casa := self._casa_em(posicao):
            self.sessao.clicar_casa(casa)

    def _clicar_no_inicio(self, botao: tuple) -> None:
        escolhas = self.escolhas
        match botao:
            case (inicio.NIVEL,):
                self._jogar_nivel(list(self.sessao.niveis)[escolhas.nivel], escolhas.semente)
                return
            case (inicio.CONTINUAR,):
                partida = self.sessao.guardada
                self._avisar_espera(partida and partida.nivel)
                if not self.sessao.continuar():
                    return
            case (inicio.JOGAR,):
                self.sessao.jogar_contra(escolhas.rival, escolhas.semente, escolhas.jogo)
                self.ajuda_aberta = not self.ajuda_lida
            case (inicio.DEMONSTRAR,):
                self.sessao.demonstrar(tuple(escolhas.agentes), escolhas.semente)
            case (inicio.AJUDA,):
                self._mudar_ajuda(True)
                return
            case (inicio.OPCOES,):
                self.opcoes_abertas = True
                return
            case (inicio.ESTUDO,):
                self.janela_do_estudo = CONSENTIMENTO
                return
            case (inicio.SAIR,):
                self.correr = False
                return
            case _:
                inicio.marcar(escolhas, botao)
                return
        self._entrar_no_jogo()

    def _botao_do_menu(self, posicao: tuple[int, int]) -> str | None:
        return None if self.sessao.demo else self.disposicao.botao_em(posicao)

    def _indicador_em(self, posicao: tuple[int, int]) -> str | None:
        areas = enumerate(AREAS)
        return next((a for i, a in areas if linha_do_indicador(i).collidepoint(posicao)), None)

    def _linha_do_plano_em(self, posicao: tuple[int, int]) -> int | None:
        plano = self.sessao.planeamento
        linhas = range(len(plano.tipos)) if plano else ()
        return next((i for i in linhas if linha_do_plano(i).collidepoint(posicao)), None)

    def _clicar_no_conselheiro(self, conversa: Conversa, posicao: tuple[int, int]) -> None:
        if SEGUINTE.collidepoint(posicao):
            conversa.seguinte()
        elif not conversa.abertos:
            for i in range(POR_PAGINA):
                if linha_do_conselho(i).collidepoint(posicao):
                    conversa.abrir_conselho(i)
        else:
            for linha in conselheiro.linhas_do_porque(conversa):
                if linha.rect.collidepoint(posicao):
                    conversa.aprofundar(linha.facto)
                    return
