"""Segue uma pessoa durante a partida: adivinha o estilo, ajusta o desafio e dá missões."""

from dataclasses import asdict

from ecocity.aprendizagem import missoes
from ecocity.aprendizagem.desafio import Desafio
from ecocity.aprendizagem.historico import Historico
from ecocity.aprendizagem.missoes import Missao
from ecocity.aprendizagem.modelo import EstiloPrevisto, Modelo, Sinal
from ecocity.aprendizagem.perfil import PerfilDoJogador
from ecocity.logica.conhecimento import Base
from ecocity.nucleo.accoes import Accao
from ecocity.nucleo.estado import Estado
from ecocity.nucleo.indicadores import combinar, ids, indicadores
from ecocity.nucleo.niveis import Nivel
from ecocity.nucleo.regras import Regras


class Acompanhamento:
    """Sem ``modelo`` não há estilo: as missões apontam à área mais fraca."""

    def __init__(
        self,
        regras: Regras,
        base: Base,
        jogador: int,
        modelo: Modelo | None = None,
        perfil: PerfilDoJogador | None = None,
        nivel: Nivel | None = None,
        adapta: bool = False,
    ):
        """``adapta``: o rival muda de força, e o desafio compara as duas cidades."""
        self.regras, self.jogador, self.modelo = regras, jogador, modelo
        self.perfil, self.nivel, self.adapta = perfil or PerfilDoJogador(), nivel, adapta
        self.historico = Historico(jogador, base)
        self.desafio = Desafio(regras, self.perfil.desafio)
        self.previsto: EstiloPrevisto | None = None
        self.sinais: list[Sinal] = []  # o que mais pesou na previsão
        self.missao: Missao | None = None
        self.acabadas: list[tuple[Missao, bool]] = []  # com ``True`` se foi cumprida
        self.acabou_agora: tuple[Missao, bool] | None = None  # no último turno completo

    @property
    def estrelas(self) -> int:
        """As que ganhou nesta partida."""
        return sum(cumprida for _, cumprida in self.acabadas)

    def observar(self, antes: Estado, accao: Accao, depois: Estado) -> None:
        """Vê todas as jogadas. No fim de cada turno, volta a avaliar a pessoa."""
        self.historico.observar(antes, accao, depois)
        if antes.jogador == 1:
            self._fim_do_turno(antes.turno, depois)

    def _fim_do_turno(self, turno: int, estado: Estado) -> None:
        notas = indicadores(estado, self.jogador)
        do_rival = ids(estado, 1 - self.jogador) if self.adapta else None
        self.desafio.observar(turno, combinar(notas, **self.regras["ids"]), do_rival)
        if self.modelo:
            self.previsto = self.modelo.prever(self.historico)
            if self.previsto:
                self.sinais = self.modelo.explicar(self.historico.entradas)
        self._ver_missao(turno, asdict(notas), estado.resultado is not None)

        perfil, resultado = self.perfil, estado.resultado
        perfil.desafio = self.desafio.valor
        if resultado:
            perfil.partidas += 1
            passou = self.nivel is not None and self.nivel.passou(estado, self.jogador)
            em_equipa = self.nivel is not None and self.nivel.equipa
            perfil.vitorias += passou if em_equipa else resultado.vencedor == self.jogador
            if passou and self.nivel.id not in perfil.niveis:
                perfil.niveis.append(self.nivel.id)
            certeza = self.regras["estilo"]["confianca"]
            if self.previsto and self.previsto.confianca >= certeza:
                perfil.estilo = self.previsto.estilo
        perfil.guardar()

    def _ver_missao(self, turno: int, notas: dict[str, float], acabou: bool) -> None:
        self.acabou_agora = None
        if self.missao:
            cumprida = self.missao.cumprida(notas)
            if not cumprida and turno < self.missao.prazo and not acabou:
                return
            self.acabou_agora = self.missao, cumprida
            self.acabadas.append(self.acabou_agora)
            self.perfil.estrelas += cumprida
            self.missao = None
        # Quem está a aprender já tem um guia: uma missão ao mesmo tempo baralhava.
        if not acabou and not (self.nivel and self.nivel.guia):
            self.missao = missoes.escolher(
                self.regras, notas, turno, self.desafio.valor, self.previsto
            )
