"""O que faz cada tecla."""

import pygame

from ecocity.interface.sessao import HUMANO
from ecocity.interface.vista import VISTA

ALGARISMOS = "0123456789"


class Teclado:
    """A parte de ``App`` que responde ao teclado."""

    def _tecla(self, tecla: int) -> None:
        if self.janela_do_estudo:
            if tecla == pygame.K_ESCAPE:
                self.janela_do_estudo = None
        elif self.opcoes_abertas:
            if tecla in (pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_KP_ENTER):
                self.opcoes_abertas = False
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
        elif tecla == pygame.K_m:
            self.sessao.alternar_calor()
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
            self.sessao.alternar_conselheiro()
        elif tecla == pygame.K_F5:
            self.sessao.alternar_estilo()
        elif tecla == pygame.K_ESCAPE:
            if self.sessao.planeamento:
                self.sessao.alternar_plano()
            elif self._largar():
                pass
            elif self.sessao.mapa_de_calor:
                self.sessao.alternar_calor(self.sessao.mapa_de_calor)
            else:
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
                self.sessao.recuar_conselheiro()
            elif self.sessao.a_rever:
                self.sessao.ver_agora()
            self.sessao.seguir(None)
        self.sessao.cancelar()
        return havia
