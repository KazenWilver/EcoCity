"""Liga a janela, o rato e o teclado à sessão, e desenha tudo."""

import ctypes
import sys
from concurrent.futures import ProcessPoolExecutor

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
    tinta,
)
from ecocity.interface.conversa import POR_PAGINA, Conversa
from ecocity.interface.demonstracao import Escolhas
from ecocity.interface.disposicao import (
    AJUDA,
    ALTURA,
    ANTERIOR,
    CENTRAR,
    ESTILO,
    FECHAR_GUIA,
    INDICADORES,
    INICIO,
    LARGURA,
    MAIS,
    MENOS,
    MENSAGEM,
    MENU,
    MINIMAPA,
    PAINEIS,
    PESQUISA,
    PORQUE,
    PROXIMA,
    RAIO_X,
    SEGUINTE,
    TOPO,
    Disposicao,
    ajustar,
    linha_do_conselho,
    linha_do_plano,
    medidas,
)
from ecocity.interface.passeio import Passeio
from ecocity.interface.sessao import DEMOLIR, HUMANO, Quem, Sessao
from ecocity.interface.som import Som
from ecocity.interface.terreno import Terreno
from ecocity.interface.vida import Vida
from ecocity.nucleo.mapa import Casa
from ecocity.nucleo.regras import carregar_regras

ESQUERDO, MEIO, DIREITO = 1, 2, 3
ALGARISMOS = "0123456789"
CONSENTIMENTO, CARTA = "consentimento", "carta"
PARTIDA = PERFIL.parent / "partida.json"

# As teclas que movem a vista, e para onde.
VISTA = {pygame.K_a: (1, 0), pygame.K_d: (-1, 0), pygame.K_w: (0, 1), pygame.K_s: (0, -1)}
PONTOS_POR_MS = 0.9
ARRASTAR = 5  # pontos que o rato anda antes de um clique passar a ser arrastar
BORDA = 2  # com o rato encostado à borda do ecrã, a vista também desliza


class Montra:
    """A cidade que se vê atrás do ecrã inicial: dois agentes rápidos a jogar sozinhos."""

    def __init__(self, sessao: Sessao, ms_por_custo: float):
        self.sessao = sessao
        self.passeio = Passeio(sessao, ms_por_custo)
        self.vida = Vida()

    def passar_tempo(self, ms: int) -> None:
        if self.sessao.acabou:
            self.sessao.recomecar()
            self.passeio.limpar()
            self.vida.limpar()
        self.sessao.passar_tempo(ms)
        self.sessao.sons.clear()
        self.passeio.passar_tempo(ms)
        estado = self.sessao.estado
        self.vida.passar_tempo(estado, ms, mapa.imagens(estado))


def criar_montra(semente: int, ms_por_custo: float) -> Montra:
    sessao = Sessao(carregar_regras(), semente, 0)
    sessao.demonstrar(("reactivo", "qlearning"), semente)
    return Montra(sessao, ms_por_custo)


class App:
    """Tudo o que não depende de haver uma janela aberta, para se poder testar."""

    def __init__(self, sessao: Sessao, ms_por_custo: float, som: Som | None = None):
        self.sessao = sessao
        self.som = som  # sem ele, joga-se em silêncio
        self.ecra: pygame.Surface | None = None  # a janela, para avisar antes de uma espera
        self.passeio = Passeio(sessao, ms_por_custo)
        self.vida = Vida()
        self.disposicao = Disposicao(sessao.regras)
        self.terreno = Terreno(sessao.regras.mapa)
        self.paineis = True  # os dois da direita; Tab esconde-os
        self.bordas = False  # só em ecrã inteiro: numa janela, o rato sai dela
        self._teclas_da_vista: set[int] = set()
        self._agarrado: tuple[int, int] | None = None  # onde se carregou no mapa
        self._a_arrastar = False
        self.montra: Montra | None = None  # só há com uma janela aberta
        self._vista_seguida = None  # a última decisão a que a câmara foi
        self.rato = (-1, -1)
        self.escolhas = Escolhas(
            sessao.semente,
            tamanhos=tuple(sessao.regras_do_jogo["tamanhos"]),
            quantos_niveis=len(sessao.niveis),
        )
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
        self._ver_cidade()

    # Janela e câmara

    def redimensionar(self, ecra: pygame.Surface) -> None:
        """Ajusta os painéis e a vista a uma janela com outro tamanho."""
        self.ecra = ecra
        escala, tamanho = medidas(*ecra.get_size())
        tinta.mudar_escala(escala)
        ajustar(*tamanho)
        self._ver_cidade()

    @property
    def livre(self) -> pygame.Rect:
        """A parte da janela que os painéis não tapam."""
        direita = INDICADORES.x if self.paineis else INDICADORES.right + 16
        return pygame.Rect(0, TOPO.bottom, direita, MENSAGEM.y - TOPO.bottom)

    def _ver_cidade(self, jogador: int = HUMANO) -> None:
        """Na demonstração vêem-se as duas; numa partida, a de quem joga."""
        if self.inicio_aberto:
            ao_lado = pygame.Rect(inicio.CAIXA.right, 0, INDICADORES.right - inicio.CAIXA.right, 0)
            ao_lado.h = inicio.LEGENDA.bottom
            self.disposicao.ver_tudo(ao_lado)
        elif self.sessao.demo:
            self.disposicao.ver_tudo(self.livre)
        else:
            self.disposicao.ver_distrito(jogador, self.livre)

    def _mudar_paineis(self) -> None:
        self.paineis = not self.paineis
        self.disposicao.centrar_em(self.livre)

    def _acertar_mapa(self) -> None:
        """Numa cidade com outro tamanho, a câmara e o chão são outros."""
        if self.sessao.regras.mapa != self.disposicao.mapa:
            self.disposicao.mudar_mapa(self.sessao.regras.mapa)
            self.terreno = Terreno(self.sessao.regras.mapa)

    @property
    def _painel_a_vista(self) -> bool:
        """Uma ficha, um plano ou a Kianda abrem o painel, mesmo que esteja escondido."""
        sessao = self.sessao
        aberto = sessao.planeamento or sessao.algum_painel_aberto or sessao.guia_a_vista
        return bool(self.paineis or aberto)

    def _tapar(self) -> None:
        """Diz à disposição que caixas estão por cima do mapa."""
        caixas = [TOPO, MINIMAPA, MAIS, MENOS, CENTRAR, PAINEIS]
        caixas += [MENU] if not self.sessao.demo else [comandos.CAIXA]
        if self.paineis:
            caixas.append(INDICADORES)
        if self._painel_a_vista:
            caixas.append(RAIO_X)
        self.disposicao.tapa = tuple(caixas)

    def _clicar_na_vista(self, posicao: tuple[int, int]) -> bool:
        """O mapa pequeno e os botões ao lado dele."""
        camara = self.disposicao.camara
        if MINIMAPA.collidepoint(posicao):
            camara.olhar(*mapa.do_mini(self.disposicao.mapa, posicao))
        elif MAIS.collidepoint(posicao):
            camara.aproximar(1)
        elif MENOS.collidepoint(posicao):
            camara.aproximar(-1)
        elif CENTRAR.collidepoint(posicao):
            self._ver_cidade()
        elif PAINEIS.collidepoint(posicao):
            self._mudar_paineis()
        else:
            return False
        return True

    def _mover_rato(self, posicao: tuple[int, int]) -> None:
        antes, self.rato = self.rato, posicao
        if self._agarrado is None:
            return
        dx, dy = posicao[0] - self._agarrado[0], posicao[1] - self._agarrado[1]
        if not self._a_arrastar and abs(dx) + abs(dy) > ARRASTAR:
            self._a_arrastar, antes = True, self._agarrado
        if self._a_arrastar:
            escala = tinta.escala()
            dx, dy = posicao[0] - antes[0], posicao[1] - antes[1]
            self.disposicao.camara.deslizar(dx * escala, dy * escala)

    @property
    def _ponto_do_rato(self) -> tuple[int, int] | None:
        return tinta.ponto(self.rato) if self.rato[0] >= 0 else None

    def _soltar(self, posicao: tuple[int, int]) -> None:
        """Só é um clique no mapa se o rato não andou: arrastar é para ver outro sítio."""
        clicou = self._agarrado is not None and not self._a_arrastar
        self._agarrado, self._a_arrastar = None, False
        if clicou:
            self._clicar_no_mapa(posicao)

    def _deslizar(self, ms: int) -> None:
        """Com as teclas ou com o rato encostado à borda do ecrã."""
        dx = sum(VISTA[t][0] for t in self._teclas_da_vista)
        dy = sum(VISTA[t][1] for t in self._teclas_da_vista)
        if self.bordas and self.rato[0] >= 0 and self.ecra:
            largura, altura = tinta.logico(self.ecra.get_size())
            x, y = self.rato
            dx += (x <= BORDA) - (x >= largura - 1 - BORDA)
            dy += (y <= BORDA) - (y >= altura - 1 - BORDA)
        if dx or dy:
            passo = PONTOS_POR_MS * ms * tinta.escala()
            self.disposicao.camara.deslizar(dx * passo, dy * passo)

    def _seguir_decisao(self) -> None:
        """Ao rever, a câmara vai à casa da decisão, se não estiver à vista."""
        vista = self.sessao.vista if self.sessao.a_rever else None
        if vista is self._vista_seguida:
            return
        self._vista_seguida = vista
        if vista and vista.casa:
            x, y = tinta.logico(self.disposicao.meio(vista.casa))
            if not self.livre.inflate(-60, -60).collidepoint(x, y):
                self.disposicao.camara.olhar(vista.casa[0] + 0.5, vista.casa[1] + 0.5)

    # Rato e teclado

    def processar(self, evento: pygame.event.Event) -> None:
        if evento.type == pygame.QUIT:
            self.correr = False
        elif evento.type == pygame.MOUSEMOTION:
            self._mover_rato(tinta.logico(evento.pos))
        elif evento.type == pygame.MOUSEBUTTONDOWN:
            self.rato = tinta.logico(evento.pos)
            self._tapar()
            if evento.button == ESQUERDO:
                self._clicar(self.rato)
            elif evento.button == DIREITO:
                self._largar()
            elif evento.button == MEIO and not self._janela_aberta:
                self._agarrado, self._a_arrastar = self.rato, True
        elif evento.type == pygame.MOUSEBUTTONUP and evento.button in (ESQUERDO, MEIO):
            self._soltar(tinta.logico(evento.pos))
        elif evento.type == pygame.MOUSEWHEEL and not self._janela_aberta:
            self.disposicao.camara.aproximar(evento.y, self._ponto_do_rato)
        elif evento.type == pygame.KEYDOWN:
            self._tecla(evento.key)
        elif evento.type == pygame.KEYUP:
            self._teclas_da_vista.discard(evento.key)

    def _marcar_nivel(self) -> None:
        """O primeiro nível que ainda não se passou."""
        passados = self.sessao.perfil.niveis
        por_passar = [i for i, id_ in enumerate(self.sessao.niveis) if id_ not in passados]
        self.escolhas.nivel = por_passar[0] if por_passar else 0

    @property
    def _montra_a_vista(self) -> bool:
        return bool(self.montra and self.inicio_aberto and not self.ja_comecou)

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
        elif tecla in VISTA:
            self._teclas_da_vista.add(tecla)
        elif tecla in (pygame.K_PLUS, pygame.K_KP_PLUS):
            self.disposicao.camara.aproximar(1)
        elif tecla in (pygame.K_MINUS, pygame.K_KP_MINUS):
            self.disposicao.camara.aproximar(-1)
        elif tecla == pygame.K_c:
            self.disposicao.ver_distrito(HUMANO, self.livre)
        elif tecla == pygame.K_r:
            self.disposicao.ver_distrito(1 - HUMANO, self.livre)
        elif tecla == pygame.K_t:
            self.disposicao.ver_tudo(self.livre)
        elif tecla == pygame.K_TAB:
            self._mudar_paineis()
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
            self._ver_cidade()

    def _mudar_ajuda(self, aberta: bool) -> None:
        self.ajuda_aberta = aberta
        self.ajuda_lida = True

    def _abrir_inicio(self) -> None:
        self.escolhas.semente = self.sessao.semente
        self._marcar_nivel()
        self.inicio_aberto, self.pausa_aberta = True, False
        self._ver_cidade()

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
        self._limpar()
        self._ver_cidade()

    def _limpar(self) -> None:
        self._acertar_mapa()
        self.passeio.limpar()
        self.vida.limpar()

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
                self._limpar()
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
        elif not self.disposicao.tapado(posicao):
            self._agarrado = posicao  # decide-se ao largar

    def _clicar_no_mapa(self, posicao: tuple[int, int]) -> None:
        if quem := self._cidadao_em(posicao):
            self.sessao.seguir(quem)
        elif casa := self._casa_em(posicao):
            self.sessao.clicar_casa(casa)

    def _casa_em(self, posicao: tuple[int, int]) -> Casa | None:
        """Para construir conta o chão; para ver ou demolir, também se pode apontar ao telhado."""
        casa = self.disposicao.casa_em(posicao)
        sessao = self.sessao
        if posicao[0] < 0 or self.disposicao.tapado(posicao) or sessao.planeamento:
            return casa
        if sessao.escolha and sessao.escolha != DEMOLIR:
            return casa
        ponto = tinta.ponto(posicao)
        return mapa.edificio_em(self.disposicao, sessao.estado_visto, ponto) or casa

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
                self.sessao.jogar_contra(escolhas.rival, escolhas.semente, escolhas.tamanho)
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
        if self.disposicao.tapado(posicao):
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
            self._deslizar(ms)
        if self._montra_a_vista:
            self.montra.passar_tempo(ms)
        estado = self.sessao.estado
        self.vida.passar_tempo(estado, ms, mapa.imagens(estado))
        self._seguir_decisao()
        self.disposicao.camara.passar_tempo(ms)
        if self.som:
            self.som.tocar(self.sessao.sons)
        self.sessao.sons.clear()

    def desenhar(self, ecra: pygame.Surface) -> None:
        sessao, rato = self.sessao, self.rato
        coberto = self._janela_aberta or self._fim_a_vista
        self._tapar()
        # Sem realces por baixo de uma janela nem enquanto se arrasta o mapa.
        no_jogo = (-1, -1) if coberto or self._a_arrastar else rato
        casa = self._casa_em(no_jogo)

        candidata = raio_x.casa_em(sessao, no_jogo) if self._painel_a_vista else None
        # Antes da primeira partida, atrás do ecrã inicial vê-se a montra.
        cena = self.montra if self._montra_a_vista else self
        vivos = (cena.sessao, cena.passeio, cena.vida)
        mapa.desenhar(ecra, self.disposicao, self.terreno, *vivos, casa, candidata)
        if self._montra_a_vista:
            inicio.legenda(ecra, self.montra.sessao)
        elif not self.inicio_aberto:
            self._desenhar_paineis(ecra, casa, no_jogo)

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
            if sessao.ganhou:
                janelas.confetes(ecra, self.vida.relogio)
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

    def _desenhar_paineis(self, ecra: pygame.Surface, casa: Casa | None, rato) -> None:
        sessao = self.sessao
        paineis.topo(ecra, sessao, rato)
        mapa.minimapa(ecra, self.disposicao, sessao)
        comandos.vista(ecra, rato, self.paineis)
        menu.mensagem(ecra, sessao)
        if self.paineis:
            paineis.indicadores(ecra, sessao, rato)
        if self._painel_a_vista:
            paineis.painel(ecra, sessao, casa, rato)
        if sessao.demo:
            comandos.desenhar(ecra, sessao, rato)
        else:
            menu.desenhar(ecra, self.disposicao, sessao, rato)


def abrir_janela(inteiro: bool) -> pygame.Surface:
    """Ecrã inteiro com os pontos todos do ecrã, ou uma janela que se pode esticar."""
    if inteiro:
        return pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
    return pygame.display.set_mode((LARGURA, ALTURA), pygame.RESIZABLE)


def main(semente: int) -> None:
    opcoes = carregar("interface")
    # Noutro processo, e não noutra linha de execução: em Python só uma corre de cada vez.
    pensador = ProcessPoolExecutor(max_workers=1)
    pensador.submit(carregar_regras)  # acorda-o já, para não se esperar na primeira jogada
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
    if sys.platform == "win32":
        # Sem isto, o Windows amplia a janela e as imagens ficam desfocadas.
        ctypes.windll.user32.SetProcessDPIAware()
    pygame.mixer.pre_init(buffer=512)  # sem isto, o som chegava atrasado
    pygame.init()
    pygame.display.set_caption("EcoCity")
    inteiro = opcoes["ecra_inteiro"]
    ecra = abrir_janela(inteiro)
    relogio = pygame.time.Clock()
    app = App(sessao, opcoes["ms_por_custo"], Som(sessao.perfil.som))
    app.montra = criar_montra(semente, opcoes["ms_por_custo"])
    app.bordas = inteiro
    app.redimensionar(ecra)
    while app.correr:
        for evento in pygame.event.get():
            if evento.type == pygame.KEYDOWN and evento.key == pygame.K_F11:
                inteiro = app.bordas = not inteiro
                app.redimensionar(abrir_janela(inteiro))
            elif evento.type == pygame.VIDEORESIZE:
                app.redimensionar(pygame.display.get_surface())
            else:
                app.processar(evento)
        app.passar_tempo(relogio.tick(opcoes["imagens_por_segundo"]))
        app.desenhar(app.ecra)
        pygame.display.flip()
    pensador.shutdown(wait=False, cancel_futures=True)
    pygame.quit()
