"""A câmara e o que está por baixo do rato."""

import pygame

from ecocity.interface import (
    comandos,
    inicio,
    mapa,
    tinta,
)
from ecocity.interface.disposicao import (
    CENTRAR,
    INDICADORES,
    MAIS,
    MENOS,
    MENSAGEM,
    MENU,
    MINIMAPA,
    PAINEIS,
    RAIO_X,
    TOPO,
    ajustar,
    medidas,
)
from ecocity.interface.sessao import HUMANO, NO_QUE_HA, Quem
from ecocity.interface.terreno import Terreno
from ecocity.nucleo.mapa import Casa

# As teclas que movem a vista, e para onde.
VISTA = {pygame.K_a: (1, 0), pygame.K_d: (-1, 0), pygame.K_w: (0, 1), pygame.K_s: (0, -1)}
PONTOS_POR_MS = 0.9
ARRASTAR = 5  # pontos que o rato anda antes de um clique passar a ser arrastar
BORDA = 2  # com o rato encostado à borda do ecrã, a vista também desliza


class Vista:
    """A parte de ``App`` que trata da câmara, dos painéis à vista e do rato no mapa."""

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
        """Uma ficha, um plano ou o Willfredy abrem o painel, mesmo que esteja escondido."""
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

    def _casa_em(self, posicao: tuple[int, int]) -> Casa | None:
        """Para construir conta o chão; com um edifício já feito, também se aponta ao telhado."""
        casa = self.disposicao.casa_em(posicao)
        sessao = self.sessao
        if posicao[0] < 0 or self.disposicao.tapado(posicao) or sessao.planeamento:
            return casa
        if sessao.escolha and sessao.escolha not in NO_QUE_HA:
            return casa
        ponto = tinta.ponto(posicao)
        return mapa.edificio_em(self.disposicao, sessao.estado_visto, ponto) or casa

    def _cidadao_em(self, posicao: tuple[int, int]) -> Quem | None:
        """Com um edifício escolhido, o clique é para construir e não para ver cidadãos."""
        if self.sessao.escolha or self.sessao.planeamento or self.sessao.a_rever:
            return None
        if self.disposicao.tapado(posicao):
            return None
        return mapa.cidadao_em(self.disposicao, self.passeio, posicao)
