"""O desafio D ajusta a força do rival ao jogador. É uma regra com histerese, não um modelo."""

from dataclasses import dataclass

from ecocity.nucleo.regras import Regras


@dataclass(frozen=True)
class Forca:
    """Como joga o rival. ``sobe`` e ``desce`` são os dois limites de D para lá entrar e sair."""

    id: str
    nome: str
    profundidade: int
    folga: float  # pontos que aceita perder: sorteia uma das que não passam disto
    sobe: float = 0.0
    desce: float = 0.0


def ler_forcas(regras: Regras) -> tuple[Forca, ...]:
    """Do mais fraco ao mais forte, pela ordem do ficheiro."""
    return tuple(Forca(id=i, **dados) for i, dados in regras["forcas"].items())


class Desafio:
    """Sobe quando a cidade vai à frente e desce quando fica para trás.

    Contra um rival que muda de força, o que interessa é se a partida está equilibrada: compara-se
    com a cidade dele. Contra os outros, que jogam sempre igual, compara-se com o normal do turno.
    """

    def __init__(self, regras: Regras, inicio: float | None = None):
        """``inicio`` é o D com que a pessoa acabou a última partida."""
        self._opcoes = regras["desafio"]
        self.forcas = ler_forcas(regras)
        self.valor: float = self._opcoes["inicio"] if inicio is None else inicio
        self.mudanca = 0  # no último turno: 1 subiu, -1 desceu
        self.ids: float | None = None  # o que comparou no último turno
        self.referencia: float | None = None  # e com o quê: a cidade do rival ou a curva
        self.turno = 0
        self.forca = self.forcas[0]
        self._mudar_de_forca()

    def normal(self, turno: int) -> float:
        """O IDS médio dos jogadores simulados no fim deste turno."""
        curva = self._opcoes["curva"]
        return curva[min(turno, len(curva)) - 1]

    def observar(self, turno: int, ids: float, ids_do_rival: float | None = None) -> None:
        """No fim de cada turno, com o IDS do jogador e, se ele se adaptar, o do rival."""
        self.referencia = self.normal(turno) if ids_do_rival is None else ids_do_rival
        diferenca, margem = ids - self.referencia, self._opcoes["margem"]
        self.turno, self.ids = turno, ids
        self.mudanca = (diferenca > margem) - (diferenca < -margem)
        # O arredondamento evita que 0,55 fique 0,5499999 e mude a força.
        valor = self.valor + self._opcoes["passo"] * self.mudanca
        self.valor = round(min(1.0, max(0.0, valor)), 4)
        self._mudar_de_forca()

    def _mudar_de_forca(self) -> None:
        i = self.forcas.index(self.forca)
        while i + 1 < len(self.forcas) and self.valor >= self.forcas[i + 1].sobe:
            i += 1
        while i > 0 and self.valor < self.forcas[i].desce:
            i -= 1
        self.forca = self.forcas[i]
