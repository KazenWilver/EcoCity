"""Liga a janela, o rato e o teclado à sessão, e desenha tudo."""

import pygame

from ecocity.interface import (
    comandos,
    inicio,
    janelas,
    mapa,
    menu,
    movimento,
    opcoes,
    paineis,
    raio_x,
    tinta,
)
from ecocity.interface.cliques import CARTA, CONSENTIMENTO, Cliques
from ecocity.interface.demonstracao import Escolhas
from ecocity.interface.disposicao import (
    Disposicao,
)
from ecocity.interface.montra import Montra
from ecocity.interface.passeio import Passeio
from ecocity.interface.sessao import Sessao
from ecocity.interface.som import Som
from ecocity.interface.teclado import Teclado
from ecocity.interface.terreno import Terreno
from ecocity.interface.vida import Flutuante, Vida
from ecocity.interface.vista import Vista
from ecocity.nucleo.mapa import Casa

ESQUERDO, MEIO, DIREITO = 1, 2, 3
TRANSICAO_MS = 260


class App(Vista, Teclado, Cliques):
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
        self._efeitos_vistos = 0  # as jogadas que já mostraram o que mudaram
        self._anterior: pygame.Surface | None = None  # a imagem de onde vem a transição
        self._transicao = 1.0
        self._aberto: tuple | None = None  # o que estava aberto na última imagem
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
        self.opcoes_abertas = False  # por cima do início ou da pausa
        self.nivel_aberto = False  # a apresentação do nível, antes de começar
        self.ajuda_aberta = False
        self.ajuda_lida = False  # quem joga pela primeira vez vê-a antes de começar
        self.janela_do_estudo: str | None = None  # CONSENTIMENTO ou CARTA
        self.ja_comecou = False
        self.fim_fechado = False  # para rever as decisões depois de a partida acabar
        self.correr = True
        self.animar = False  # liga-o quem abre a janela
        self._ver_cidade()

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
            or self.opcoes_abertas
        )

    @property
    def _fim_a_vista(self) -> bool:
        return self.sessao.acabou and not self.fim_fechado

    def _mudar_ajuda(self, aberta: bool) -> None:
        self.ajuda_aberta = aberta
        self.ajuda_lida = True

    def _abrir_inicio(self) -> None:
        self.escolhas.semente = self.sessao.semente
        self._marcar_nivel()
        self.inicio_aberto, self.pausa_aberta = True, False
        self._ver_cidade()

    def _entrar_no_jogo(self) -> None:
        self.ja_comecou, self.inicio_aberto, self.fim_fechado = True, False, False
        self._limpar()
        self._ver_cidade()

    def _limpar(self) -> None:
        movimento.esquecer()
        self._acertar_mapa()
        self.passeio.limpar()
        self.vida.limpar()
        self._efeitos_vistos = len(self.sessao.efeitos)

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

    def _aplicar_opcoes(self) -> None:
        """Só com uma janela a sério (``animar``) é que os números andam devagar."""
        opcoes.aplicar(self.sessao.perfil, self.som, self.animar)
        self.sessao.atraso_rival_ms = opcoes.VELOCIDADES.get(
            self.sessao.perfil.velocidade, self.sessao.atraso_rival_ms
        )

    def _mudar_opcao(self, nome: str, passo: int) -> None:
        opcoes.mudar(self.sessao.perfil, nome, passo)
        self._aplicar_opcoes()
        if self.som and nome == opcoes.VOLUME:
            self.som.tocar(["construir"])

    def passar_tempo(self, ms: int) -> None:
        movimento.passar(ms)
        if not self._janela_aberta:
            self.sessao.passar_tempo(ms)
            self.passeio.passar_tempo(ms)
            self._deslizar(ms)
        if self._montra_a_vista:
            self.montra.passar_tempo(ms)
        estado = self.sessao.estado
        self.vida.passar_tempo(estado, ms, mapa.imagens(estado))
        self._mostrar_efeitos()
        self._transicao = min(1.0, self._transicao + ms / TRANSICAO_MS)
        self._seguir_decisao()
        self.disposicao.camara.passar_tempo(ms)
        if self.som:
            self.som.tocar(self.sessao.sons)
        self.sessao.sons.clear()

    def _mostrar_efeitos(self) -> None:
        """Faz subir do edifício o que a última jogada mudou na cidade."""
        novos = self.sessao.efeitos[self._efeitos_vistos :]
        self._efeitos_vistos = len(self.sessao.efeitos)
        if movimento.ligado():
            self.vida.textos += [Flutuante(e.casa, e.linhas) for e in novos if e.casa and e.linhas]

    @property
    def _o_que_esta_aberto(self) -> tuple:
        sessao = self.sessao
        return (
            *(self.inicio_aberto, self.ajuda_aberta, self.pausa_aberta, self.opcoes_abertas),
            *(self.nivel_aberto, self.janela_do_estudo, self._fim_a_vista, self.paineis),
            *(bool(sessao.planeamento), bool(sessao.conversa), bool(sessao.seguido)),
            *(sessao.ver_estilo, sessao.ver_pesquisa, sessao.mapa_de_calor),
            self.escolhas.separador,
        )

    def desenhar(self, ecra: pygame.Surface) -> None:
        """Quando se abre ou fecha alguma coisa, a imagem nova aparece por cima da anterior."""
        aberto = self._o_que_esta_aberto
        if movimento.ligado() and self._aberto not in (None, aberto):
            self._anterior, self._transicao = ecra.copy(), 0.0
        self._aberto = aberto
        self._desenhar_tudo(ecra)
        if self._anterior and self._transicao < 1 and self._anterior.get_size() == ecra.get_size():
            self._anterior.set_alpha(round(255 * (1 - self._transicao) ** 2))
            ecra.blit(self._anterior, (0, 0))
        else:
            self._anterior = None

    def _desenhar_tudo(self, ecra: pygame.Surface) -> None:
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
        elif self.opcoes_abertas:
            opcoes.desenhar(ecra, sessao.perfil, rato)
        elif self.ajuda_aberta:
            janelas.ajuda(ecra, sessao, rato)
        elif self.inicio_aberto:
            inicio.desenhar(ecra, self.escolhas, rato, sessao)
        elif self.nivel_aberto:
            janelas.nivel(ecra, sessao, rato)
        elif self.pausa_aberta:
            janelas.pausa(ecra, rato)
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
