"""O que cada jogada mudou e a história da partida. Não usa Pygame."""

from dataclasses import asdict, dataclass

from ecocity.interface.nomes import AREAS
from ecocity.nucleo.accoes import Accao, Poupar, so_a_accao
from ecocity.nucleo.estado import Estado
from ecocity.nucleo.indicadores import combinar, indicadores
from ecocity.nucleo.mapa import Casa
from ecocity.nucleo.simulacao import receita

POUCO = 1.0  # mudanças mais pequenas não se mostram


def _com_sinal(valor: int, de_que: str) -> str:
    return f"{'+' if valor > 0 else '−'}{abs(valor)} {de_que}"


@dataclass(frozen=True)
class Efeito:
    """O que uma jogada muda por si, antes de a cidade viver o turno."""

    turno: int
    jogador: int
    casa: Casa | None
    texto: str
    ids: float
    moedas: int  # por turno
    areas: tuple[tuple[str, float], ...]  # da que mais mudou à que menos mudou

    @property
    def linhas(self) -> list[tuple[str, bool]]:
        """O que se escreve por cima do edifício, com ``True`` se for bom."""
        linhas = []
        if self.moedas:
            linhas.append((_com_sinal(self.moedas, "moedas por turno"), self.moedas > 0))
        for area, valor in self.areas[:2]:
            linhas.append((_com_sinal(round(valor), AREAS[area]), valor > 0))
        return linhas


def medir(antes: Estado, accao: Accao, texto: str, casa: Casa | None) -> Efeito | None:
    if isinstance(accao, Poupar):
        return None
    jogador, depois = antes.jogador, so_a_accao(antes, accao)
    velhas, novas = indicadores(antes, jogador), indicadores(depois, jogador)
    pesos, notas = antes.regras["ids"], asdict(novas)
    mudou = [(area, notas[area] - valor) for area, valor in asdict(velhas).items()]
    mudou = [m for m in mudou if abs(m[1]) >= POUCO]
    ganhos = [receita(e, jogador) for e in (antes, depois)]
    return Efeito(
        antes.turno,
        jogador,
        casa,
        texto,
        combinar(novas, **pesos) - combinar(velhas, **pesos),
        round(ganhos[1] - ganhos[0]),
        tuple(sorted(mudou, key=lambda m: -abs(m[1]))),
    )


def a_que_mais_pesou(efeitos: list[Efeito], jogador: int) -> Efeito | None:
    """A jogada que mais fez subir o IDS dessa cidade."""
    boas = [e for e in efeitos if e.jogador == jogador and e.ids > 0]
    return max(boas, key=lambda e: e.ids, default=None)
