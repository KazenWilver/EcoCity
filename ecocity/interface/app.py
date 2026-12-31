"""Liga a janela, o rato e o teclado à sessão, e desenha tudo."""

import pygame

from ecocity.configuracao import carregar
from ecocity.interface import janelas, mapa, menu, paineis, tema
from ecocity.interface.disposicao import AJUDA, ALTURA, LARGURA, PESQUISA, Disposicao
from ecocity.interface.passeio import Passeio
from ecocity.interface.sessao import Quem, Sessao
from ecocity.nucleo.regras import carregar_regras

ESQUERDO, DIREITO = 1, 3


class App:
    """Tudo o que não depende de haver uma janela aberta, para se poder testar."""

    def __init__(self, sessao: Sessao, ms_por_custo: float):
        self.sessao = sessao
        self.passeio = Passeio(sessao, ms_por_custo)
        self.disposicao = Disposicao(sessao.regras)
        self.rato = (-1, -1)
        self.ajuda_aberta = True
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

    def _tecla(self, tecla: int) -> None:
        if tecla == pygame.K_F1:
            self.ajuda_aberta = not self.ajuda_aberta
        elif tecla == pygame.K_F2:
            self.sessao.alternar_pesquisa()
        elif tecla == pygame.K_ESCAPE:
            if self.ajuda_aberta:
                self.ajuda_aberta = False
            else:
                self._largar()

    def _largar(self) -> None:
        """Limpa a escolha do menu; se não houver nenhuma, fecha a ficha."""
        if self.sessao.escolha is None:
            self.sessao.seguir(None)
        self.sessao.cancelar()

    def _clicar(self, posicao: tuple[int, int]) -> None:
        if self.ajuda_aberta:
            if janelas.botao_em(janelas.BOTOES_AJUDA, posicao):
                self.ajuda_aberta = False
            return
        if self.sessao.acabou:
            match janelas.botao_em(janelas.BOTOES_FIM, posicao):
                case janelas.RECOMECAR:
                    self.sessao.recomecar()
                case janelas.SAIR:
                    self.correr = False
            return
        if AJUDA.collidepoint(posicao):
            self.ajuda_aberta = True
        elif PESQUISA.collidepoint(posicao):
            if self.sessao.seguido:
                self.sessao.seguir(None)
            else:
                self.sessao.alternar_pesquisa()
        elif escolha := self.disposicao.botao_em(posicao):
            self.sessao.escolher(escolha)
        elif quem := self._cidadao_em(posicao):
            self.sessao.seguir(quem)
        elif casa := self.disposicao.casa_em(posicao):
            self.sessao.clicar_casa(casa)

    def _cidadao_em(self, posicao: tuple[int, int]) -> Quem | None:
        """Com um edifício escolhido, o clique é para construir e não para ver cidadãos."""
        if self.sessao.escolha:
            return None
        return mapa.cidadao_em(self.disposicao, self.passeio, posicao)

    def passar_tempo(self, ms: int) -> None:
        if not self.ajuda_aberta:
            self.sessao.passar_tempo(ms)
            self.passeio.passar_tempo(ms)

    def desenhar(self, ecra: pygame.Surface) -> None:
        sessao, rato = self.sessao, self.rato
        coberto = self.ajuda_aberta or sessao.acabou
        no_jogo = (-1, -1) if coberto else rato  # sem realces por baixo de uma janela
        casa = self.disposicao.casa_em(no_jogo)

        ecra.fill(tema.FUNDO)
        paineis.topo(ecra, sessao, no_jogo)
        mapa.desenhar(ecra, self.disposicao, sessao, self.passeio, casa)
        menu.mensagem(ecra, sessao)
        paineis.indicadores(ecra, sessao)
        paineis.raio_x(ecra, sessao, casa, no_jogo)
        menu.desenhar(ecra, self.disposicao, sessao, no_jogo)

        if self.ajuda_aberta:
            janelas.ajuda(ecra, sessao, rato)
        elif sessao.acabou:
            janelas.fim(ecra, sessao, rato)
        elif escolha := self.disposicao.botao_em(rato):
            linhas = menu.dica_edificio(sessao, escolha)
            menu.dica(ecra, linhas, rato, por_cima_de=self.disposicao.botoes[escolha])
        elif casa and (previsao := sessao.prever(casa)):
            menu.dica(ecra, [previsao.texto], rato, recusa=not previsao.legal)
        elif quem := self._cidadao_em(rato):
            ficha = sessao.ficha(quem)
            fazer = paineis.descrever(sessao, ficha.decisao.escolhida)
            menu.dica(ecra, [f"{ficha.nome}, {ficha.perfil.nome.lower()}", fazer], rato)
        elif casa and casa in sessao.estado.edificios:
            menu.dica(ecra, menu.dica_no_mapa(sessao, casa), rato)


def main(semente: int) -> None:
    opcoes = carregar("interface")
    sessao = Sessao(carregar_regras(), semente, opcoes["atraso_rival_ms"])
    pygame.init()
    ecra = pygame.display.set_mode((LARGURA, ALTURA), pygame.SCALED | pygame.RESIZABLE)
    pygame.display.set_caption("EcoCity")
    relogio = pygame.time.Clock()
    app = App(sessao, opcoes["ms_por_custo"])
    while app.correr:
        for evento in pygame.event.get():
            if evento.type == pygame.KEYDOWN and evento.key == pygame.K_F11:
                pygame.display.toggle_fullscreen()
            else:
                app.processar(evento)
        app.passar_tempo(relogio.tick(opcoes["imagens_por_segundo"]))
        app.desenhar(ecra)
        pygame.display.flip()
    pygame.quit()
