"""O que acontece às duas cidades ao mesmo tempo: secas, avarias, festas, chuva e neve."""

from dataclasses import dataclass, field
from random import Random
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ecocity.nucleo.estado import Estado
    from ecocity.nucleo.regras import Regras

PRIMEIRO = 4  # antes deste turno ainda não há cidade que sinta um evento


@dataclass(frozen=True)
class TipoEvento:
    """Uma linha de ``[eventos]``. Sem um campo, o evento não mexe nisso."""

    id: str
    nome: str
    texto: str  # o que muda, numa frase
    turnos: int  # quanto dura
    agua: float = 1.0  # multiplica a água das estações
    energia: float = 1.0  # multiplica a energia produzida
    solar: float = 1.0  # multiplica só a energia limpa, que vem do sol
    rio: float = 0.0  # pontos de saúde do rio por turno
    moedas: dict[str, int] = field(default_factory=dict)  # por turno e por edifício do tipo


@dataclass(frozen=True)
class Evento:
    """Um evento marcado na agenda da partida. Conta de ``inicio`` a ``fim``, inclusive."""

    tipo: str
    inicio: int
    fim: int

    def activo(self, turno: int) -> bool:
        return self.inicio <= turno <= self.fim


def activos(estado: "Estado") -> list[TipoEvento]:
    """Os que estão a acontecer neste turno."""
    if not estado.eventos:
        return []
    tipos = estado.regras.eventos
    return [tipos[e.tipo] for e in estado.eventos if e.activo(estado.turno)]


def factor(estado: "Estado", recurso: str) -> float:
    """Por quanto se multiplica a oferta de ``agua``, ``energia`` ou ``solar`` neste turno."""
    total = 1.0
    for tipo in activos(estado):
        total *= getattr(tipo, recurso)
    return total


def moedas(estado: "Estado", jogador: int) -> int:
    """O que os eventos rendem à cidade neste turno."""
    acontece = activos(estado)
    if not acontece:
        return 0
    feitos = [tipo for _, tipo in estado.do_jogador(jogador)]
    return sum(valor * feitos.count(t) for e in acontece for t, valor in e.moedas.items())


def anunciados(estado: "Estado") -> tuple[Evento, ...]:
    """Os que ainda não começaram, mas de que as duas cidades já sabem."""
    aviso = estado.regras["avisos"]["turnos"]
    return tuple(e for e in estado.eventos if 0 < e.inicio - estado.turno <= aviso)


def conhecidos(estado: "Estado") -> tuple[Evento, ...]:
    """O que qualquer presidente sabe. A IA planeia só com isto, tal como a pessoa."""
    avisados = anunciados(estado)
    return tuple(e for e in estado.eventos if e.inicio <= estado.turno or e in avisados)


def marcar(regras: "Regras", tipos: list[str], quantos: int, semente: int) -> tuple[Evento, ...]:
    """Reparte a partida em partes iguais e sorteia um evento em cada uma.

    Assim nunca há dois ao mesmo tempo, e a mesma semente dá sempre a mesma agenda.
    """
    if quantos < 1:
        return ()
    acaso, agenda = Random(f"eventos-{semente}"), []
    parte = (regras.turnos - PRIMEIRO + 1) / quantos
    # Sem repetir enquanto houver outros: uma partida mostra vários.
    baralho: list[str] = []
    for i in range(quantos):
        if not baralho:
            baralho = acaso.sample(tipos, len(tipos))
        tipo = regras.eventos[baralho.pop()]
        comeco, limite = PRIMEIRO + round(i * parte), PRIMEIRO + round((i + 1) * parte) - 1
        inicio = acaso.randint(comeco, max(comeco, limite - tipo.turnos + 1))
        agenda.append(Evento(tipo.id, inicio, min(limite, inicio + tipo.turnos - 1)))
    return tuple(agenda)
