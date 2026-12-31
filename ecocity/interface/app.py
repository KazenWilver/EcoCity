"""Liga a janela, o rato e o teclado à sessão, e desenha tudo."""

from concurrent.futures import ThreadPoolExecutor

import pygame

from ecocity.aprendizagem.estudo import PASTA
from ecocity.aprendizagem.modelo import carregar_modelo
from ecocity.aprendizagem.perfil import FICHEIRO as PERFIL
from ecocity.aprendizagem.perfil import carregar_perfil
from ecocity.configuracao import carregar
from ecocity.interface import (
    comandos,
    inicio,
    janelas,
    kianda,
    mapa,
    menu,
    paineis,
    raio_x,
    tema,
)
from ecocity.interface.conversa import POR_PAGINA, Conversa
from ecocity.interface.demonstracao import Escolhas
from ecocity.interface.disposicao import (
    AJUDA,
    ALTURA,
    ANTERIOR,
    ESTILO,
    FECHAR_GUIA,
    INICIO,
    LARGURA,
    PESQUISA,
    PORQUE,
    PROXIMA,
    RAIO_X,
    SEGUINTE,
    Disposicao,
    linha_do_conselho,
    linha_do_plano,
)
from ecocity.interface.passeio import Passeio
from ecocity.interface.sessao import Quem, Sessao
from ecocity.interface.som import Som
from ecocity.nucleo.regras import carregar_regras

ESQUERDO, DIREITO = 1, 3
ALGARISMOS = "0123456789"
CONSENTIMENTO, CARTA = "consentimento", "carta"
PARTIDA = PERFIL.parent / "partida.json"


class App:
    """Tudo o que não depende de haver uma janela aberta, para se poder testar."""

    def __init__(self, sessao: Sessao, ms_por_custo: float, som: Som | None = None):
        self.sessao = sessao
        self.som = som  # sem ele, joga-se em silêncio
        self.ecra: pygame.Surface | None = None  # a janela, para avisar antes de uma espera
        self.passeio = Passeio(sessao, ms_por_custo)
        self.disposicao = Disposicao(sessao.regras)
        self.rato = (-1, -1)
        self.escolhas = Escolhas(sessao.semente, quantos_niveis=len(sessao.niveis))
        self._marcar_nivel()
        self.inicio_aberto = True
        self.pausa_aberta = False
        self.nivel_aberto = False  # a apresentação do nível, antes de começar
        self.ajuda_aberta = False
        self.ajuda_lida = False  # quem joga pela primeira vez vê-a antes de começar
        self.janela_do_estudo: str | None = None  # CONSENTIMENTO ou CARTA
        self.ja_comecou = False
        self.fim_fechado = False  # para rever as decisões depois de a partida acabar
        self.correr = True

    def processar(self, evento: pygame.event.Event) -> None:
        if evento.type == pygame.QUIT:
            self.correr = False
        elif evento.type == pygame.MOUSEMOTION:
            self.rato = evento.pos
        elif evento.type == pygame.MOUSEBUTTONDOWN:
            self.rato = evento.pos
            if evento.button == ESQUERDO:
                self._clicar(evento.pos)
            elif evento.button == DIREITO:
                self._largar()
        elif evento.type == pygame.KEYDOWN:
            self._tecla(evento.key)

    def _marcar_nivel(self) -> None:
        """O primeiro nível que ainda não se passou."""
        passados = self.sessao.perfil.niveis
        por_passar = [i for i, id_ in enumerate(self.sessao.niveis) if id_ not in passados]
        self.escolhas.nivel = por_passar[0] if por_passar else 0

    @property
    def _janela_aberta(self) -> bool:
        """Com uma destas janelas, o tempo do jogo pára."""
        return bool(
            self.ajuda_aberta
            or self.inicio_aberto
            or self.janela_do_estudo
            or self.pausa_aberta
            or self.nivel_aberto
        )

    @property
    def _fim_a_vista(self) -> bool:
        return self.sessao.acabou and not self.fim_fechado

    def _tecla(self, tecla: int) -> None:
        if self.janela_do_estudo:
            if tecla == pygame.K_ESCAPE:
                self.janela_do_estudo = None
        elif tecla == pygame.K_F1:
            self._mudar_ajuda(not self.ajuda_aberta)
        elif self.nivel_aberto and not self.ajuda_aberta:
            if tecla in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_ESCAPE):
                self.nivel_aberto = False
        elif self.pausa_aberta and not self.ajuda_aberta:
            if tecla == pygame.K_ESCAPE:
                self.pausa_aberta = False
        elif self.inicio_aberto and not self.ajuda_aberta:
            self._tecla_no_inicio(tecla)
        elif self.ajuda_aberta or self._fim_a_vista:
            if tecla == pygame.K_ESCAPE:
                self._mudar_ajuda(False)
        elif tecla == pygame.K_LEFT:
            self.sessao.recuar_decisao()
        elif tecla == pygame.K_RIGHT:
            # Depois da última decisão, a seta pede uma jogada nova.
            if not self.sessao.avancar_decisao():
                self.sessao.uma_jogada()
        elif tecla == pygame.K_SPACE:
            self.sessao.alternar_pausa()
        elif tecla == pygame.K_F2:
            self.sessao.alternar_pesquisa()
        elif tecla == pygame.K_F3:
            self.sessao.alternar_plano()
        elif tecla == pygame.K_F4:
            self.sessao.alternar_kianda()
        elif tecla == pygame.K_F5:
            self.sessao.alternar_estilo()
        elif tecla == pygame.K_ESCAPE:
            if self.sessao.planeamento:
                self.sessao.alternar_plano()
            elif not self._largar():
                self.pausa_aberta = True  # já não havia nada para fechar

    def _tecla_no_inicio(self, tecla: int) -> None:
        """Escreve a semente. Esc volta à partida, se houver uma."""
        nome = pygame.key.name(tecla).strip("[]")  # ``[7]`` é o 7 do teclado numérico
        if nome and nome in ALGARISMOS:
            self.escolhas.escrever_algarismo(int(nome))
        elif tecla == pygame.K_BACKSPACE:
            self.escolhas.apagar_algarismo()
        elif tecla == pygame.K_ESCAPE and self.ja_comecou:
            self.inicio_aberto = False

    def _mudar_ajuda(self, aberta: bool) -> None:
        self.ajuda_aberta = aberta
        self.ajuda_lida = True

    def _abrir_inicio(self) -> None:
        self.escolhas.semente = self.sessao.semente
        self._marcar_nivel()
        self.inicio_aberto, self.pausa_aberta = True, False

    def _largar(self) -> bool:
        """Desfaz o último passo: a escolha do menu, a ficha, um "Porquê?" ou a revisão.

        Devolve ``False`` se não havia nada para desfazer.
        """
        if self.sessao.planeamento:
            self.sessao.recuar_plano()
            return True
        havia = bool(self.sessao.escolha or self.sessao.algum_painel_aberto)
        if self.sessao.escolha is None:
            if self.sessao.ver_estilo:
                self.sessao.alternar_estilo()
            elif self.sessao.conversa:
                self.sessao.recuar_kianda()
            elif self.sessao.a_rever:
                self.sessao.ver_agora()
            self.sessao.seguir(None)
        self.sessao.cancelar()
        return havia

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

    def _entrar_no_jogo(self) -> None:
        self.ja_comecou, self.inicio_aberto, self.fim_fechado = True, False, False
        self.passeio.limpar()

    def _avisar_espera(self, nivel: str | None) -> None:
        """Criar um mundo pára o jogo um instante: diz-se antes, para não parecer avariado."""
        if self.ecra and nivel in self.sessao.niveis and self.sessao.niveis[nivel].mundos:
            janelas.espera(self.ecra)
            pygame.display.flip()

    def _jogar_nivel(self, nivel: str, semente: int) -> None:
        self._avisar_espera(nivel)
        self.sessao.jogar_nivel(nivel, semente)
        self.nivel_aberto = True
        self._entrar_no_jogo()

    def _clicar_na_pausa(self, posicao: tuple[int, int]) -> None:
        match janelas.botao_em(janelas.BOTOES_PAUSA, posicao):
            case janelas.CONTINUAR:
                self.pausa_aberta = False
            case janelas.RECOMECAR:
                self._avisar_espera(self.sessao.nivel and self.sessao.nivel.id)
                self.sessao.repetir()
                self.passeio.limpar()
                self.pausa_aberta = False
            case janelas.SOM:
                self._mudar_som()
            case janelas.INICIO:
                self._abrir_inicio()
            case janelas.SAIR:
                self.correr = False

    def _mudar_som(self) -> None:
        perfil = self.sessao.perfil
        perfil.som = not perfil.som
        perfil.guardar()
        if self.som:
            self.som.ligado = perfil.som
            self.som.tocar(["construir"])

    def _clicar(self, posicao: tuple[int, int]) -> None:
        if self.janela_do_estudo:
            self._clicar_no_estudo(posicao)
            return
        if self.ajuda_aberta:
            if janelas.botao_em(janelas.BOTOES_AJUDA, posicao):
                self._mudar_ajuda(False)
            return
        if self.inicio_aberto:
            if botao := inicio.botao_em(posicao):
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
                    self.passeio.limpar()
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
        elif self.sessao.guia_a_vista and FECHAR_GUIA.collidepoint(posicao):
            self.sessao.fechar_guia()
        elif not self.sessao.demo and ESTILO.collidepoint(posicao):
            self.sessao.alternar_estilo()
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
                self.sessao.recuar_kianda()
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
            self._clicar_na_kianda(self.sessao.conversa, posicao)
        elif quem := self._cidadao_em(posicao):
            self.sessao.seguir(quem)
        elif casa := self.disposicao.casa_em(posicao):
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
                self.sessao.jogar_contra(escolhas.rival, escolhas.semente)
                self.ajuda_aberta = not self.ajuda_lida
            case (inicio.DEMONSTRAR,):
                self.sessao.demonstrar(tuple(escolhas.agentes), escolhas.semente)
            case (inicio.AJUDA,):
                self._mudar_ajuda(True)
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

    def _cidadao_em(self, posicao: tuple[int, int]) -> Quem | None:
        """Com um edifício escolhido, o clique é para construir e não para ver cidadãos."""
        if self.sessao.escolha or self.sessao.planeamento or self.sessao.a_rever:
            return None
        return mapa.cidadao_em(self.disposicao, self.passeio, posicao)

    def _linha_do_plano_em(self, posicao: tuple[int, int]) -> int | None:
        plano = self.sessao.planeamento
        linhas = range(len(plano.tipos)) if plano else ()
        return next((i for i in linhas if linha_do_plano(i).collidepoint(posicao)), None)

    def _clicar_na_kianda(self, conversa: Conversa, posicao: tuple[int, int]) -> None:
        if SEGUINTE.collidepoint(posicao):
            conversa.seguinte()
        elif not conversa.abertos:
            for i in range(POR_PAGINA):
                if linha_do_conselho(i).collidepoint(posicao):
                    conversa.abrir_conselho(i)
        else:
            for linha in kianda.linhas_do_porque(conversa):
                if linha.rect.collidepoint(posicao):
                    conversa.aprofundar(linha.facto)
                    return

    def passar_tempo(self, ms: int) -> None:
        if not self._janela_aberta:
            self.sessao.passar_tempo(ms)
            self.passeio.passar_tempo(ms)
        if self.som:
            self.som.tocar(self.sessao.sons)
        self.sessao.sons.clear()

    def desenhar(self, ecra: pygame.Surface) -> None:
        sessao, rato = self.sessao, self.rato
        coberto = self._janela_aberta or self._fim_a_vista
        no_jogo = (-1, -1) if coberto else rato  # sem realces por baixo de uma janela
        casa = self.disposicao.casa_em(no_jogo)

        ecra.fill(tema.FUNDO)
        paineis.topo(ecra, sessao, no_jogo)
        candidata = raio_x.casa_em(sessao, no_jogo)
        mapa.desenhar(ecra, self.disposicao, sessao, self.passeio, casa, candidata)
        menu.mensagem(ecra, sessao)
        paineis.indicadores(ecra, sessao, no_jogo)
        paineis.painel(ecra, sessao, casa, no_jogo)
        if sessao.demo:
            comandos.desenhar(ecra, sessao, no_jogo)
        else:
            menu.desenhar(ecra, self.disposicao, sessao, no_jogo)

        if self.janela_do_estudo == CONSENTIMENTO:
            janelas.consentimento(ecra, rato)
        elif self.janela_do_estudo == CARTA:
            janelas.carta(ecra, sessao, rato)
        elif self.ajuda_aberta:
            janelas.ajuda(ecra, sessao, rato)
        elif self.inicio_aberto:
            inicio.desenhar(ecra, self.escolhas, rato, sessao)
        elif self.nivel_aberto:
            janelas.nivel(ecra, sessao, rato)
        elif self.pausa_aberta:
            janelas.pausa(ecra, sessao.perfil.som, rato)
        elif self._fim_a_vista:
            janelas.fim(ecra, sessao, rato)
        elif escolha := self._botao_do_menu(rato):
            linhas = menu.dica_edificio(sessao, escolha)
            menu.dica(ecra, linhas, rato, por_cima_de=self.disposicao.botoes[escolha])
        elif casa and (previsao := sessao.prever(casa)):
            menu.dica(ecra, [previsao.texto], rato, recusa=not previsao.legal)
        elif casa and sessao.planeamento:
            if explicacao := sessao.planeamento.explicar(casa):
                serve, texto = explicacao
                menu.dica(ecra, [texto], rato, recusa=not serve)
        elif quem := self._cidadao_em(rato):
            ficha = sessao.ficha(quem)
            fazer = paineis.descrever(sessao, ficha.decisao.escolhida)
            menu.dica(ecra, [f"{ficha.nome}, {ficha.perfil.nome.lower()}", fazer], rato)
        elif casa and casa in sessao.estado_visto.edificios:
            menu.dica(ecra, menu.dica_no_mapa(sessao, casa), rato)


def main(semente: int) -> None:
    opcoes = carregar("interface")
    pensador = ThreadPoolExecutor(max_workers=1)
    atraso = opcoes["atraso_rival_ms"]
    sessao = Sessao(
        carregar_regras(),
        semente,
        atraso,
        executor=pensador,
        modelo=carregar_modelo(),
        perfil=carregar_perfil(),
        pasta_do_estudo=PASTA,
        ficheiro_da_partida=PARTIDA,
    )
    pygame.mixer.pre_init(buffer=512)  # sem isto, o som chegava atrasado
    pygame.init()
    ecra = pygame.display.set_mode((LARGURA, ALTURA), pygame.SCALED | pygame.RESIZABLE)
    pygame.display.set_caption("EcoCity")
    relogio = pygame.time.Clock()
    app = App(sessao, opcoes["ms_por_custo"], Som(sessao.perfil.som))
    app.ecra = ecra
    while app.correr:
        for evento in pygame.event.get():
            if evento.type == pygame.KEYDOWN and evento.key == pygame.K_F11:
                pygame.display.toggle_fullscreen()
            else:
                app.processar(evento)
        app.passar_tempo(relogio.tick(opcoes["imagens_por_segundo"]))
        app.desenhar(ecra)
        pygame.display.flip()
    pensador.shutdown(wait=False, cancel_futures=True)
    pygame.quit()
