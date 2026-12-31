"""O que se escolhe numa partida sem nível: cidade, turnos, força do rival e tempo. Sem Pygame."""

from dataclasses import dataclass

from ecocity.nucleo.eventos import Evento, marcar
from ecocity.nucleo.regras import Regras

TURNOS = (10, 20, 30, 40)
ADAPTATIVA = "adaptativa"
# Cada dificuldade é uma das forças de ``ia.toml``. A adaptativa segue o desafio.
FORCAS = {"facil": "calmo", "normal": "normal", "dificil": "forte", ADAPTATIVA: None}
DIFICULDADES = {
    "facil": ("Fácil", "o rival engana-se muitas vezes"),
    "normal": ("Normal", "o rival engana-se às vezes"),
    "dificil": ("Difícil", "o rival joga sempre o melhor que sabe"),
    ADAPTATIVA: ("Adaptativa", "o rival muda contigo, turno a turno"),
}
COM_FORCA = ("minimax", "utilidade")  # os outros não comparam jogadas: jogam sempre igual
LIMPO, VARIAVEL = "limpo", "variavel"
TEMPOS = {
    LIMPO: ("Sempre bom", "sem chuva, secas nem avarias"),
    VARIAVEL: ("Variável", "chuva, neve, secas, avarias e festas"),
}
TURNOS_POR_EVENTO = 6


@dataclass(frozen=True)
class JogoLivre:
    tamanho: str = "normal"
    turnos: int = 20
    dificuldade: str = ADAPTATIVA
    tempo: str = LIMPO

    def valido(self, regras: Regras) -> bool:
        return (
            self.tamanho in regras["tamanhos"]
            and self.turnos in TURNOS
            and self.dificuldade in FORCAS
            and self.tempo in TEMPOS
        )

    def preparar(self, regras: Regras) -> Regras:
        return regras.do_tamanho(self.tamanho).com({"partida": {"turnos": self.turnos}})

    def agenda(self, regras: Regras, semente: int) -> tuple[Evento, ...]:
        if self.tempo == LIMPO:
            return ()
        return marcar(regras, list(regras.eventos), self.turnos // TURNOS_POR_EVENTO, semente)
