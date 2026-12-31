"""Fotografia completa da partida num momento. Nunca se altera: cria-se outra."""

from dataclasses import dataclass, field

from ecocity.nucleo.eventos import Evento
from ecocity.nucleo.mapa import Casa
from ecocity.nucleo.regras import Regras, TipoEdificio


@dataclass(frozen=True)
class Edificio:
    tipo: str
    dono: int
    melhorado: bool = False


@dataclass(frozen=True)
class Cidadao:
    """O que um morador guarda de um turno para o outro. A decisão está em ``agentes``."""

    numero: int  # ordem de chegada à cidade
    perfil: str
    habitacao: Casa | None  # só é ``None`` enquanto procura a primeira
    satisfacao: float  # de 0 a 1
    turnos_mal: int = 0


@dataclass(frozen=True)
class Cidade:
    saldo: int
    turnos_negativos: int = 0
    moradores: tuple[Cidadao, ...] = ()  # por ordem de chegada
    sairam: int = 0


@dataclass(frozen=True)
class Resultado:
    """``vencedor`` é 0, 1 ou ``None`` se ninguém ganhou."""

    motivo: str
    vencedor: int | None


@dataclass(frozen=True)
class Estado:
    regras: Regras = field(repr=False, compare=False)
    turno: int
    jogador: int  # quem joga agora: 0 ou 1
    cidades: tuple[Cidade, Cidade]
    edificios: dict[Casa, Edificio]  # nunca alterar no sítio; copiar primeiro
    estradas: frozenset[Casa]
    rio: float
    resultado: Resultado | None = None
    eventos: tuple[Evento, ...] = ()  # a agenda de toda a partida
    # Contas já feitas sobre este estado. Um estado novo começa sempre sem nenhuma.
    memo: dict = field(default_factory=dict, init=False, repr=False, compare=False)
    # O último dia calculado de cada cidade. Passa para o estado seguinte, porque muitas
    # vezes nada do que os cidadãos vêem mudou. Quem o usa confirma-o primeiro.
    dias: dict = field(default_factory=dict, repr=False, compare=False)

    def do_jogador(self, jogador: int) -> list[tuple[Casa, str]]:
        """Edifícios de um jogador como pares ``(casa, tipo)``."""
        return [(c, e.tipo) for c, e in self.edificios.items() if e.dono == jogador]

    def dados(self, casa: Casa) -> TipoEdificio:
        """Os números do edifício que está nesta casa, já com a melhoria, se a tiver."""
        edificio = self.edificios[casa]
        return self.regras.dados_de(edificio.tipo, edificio.melhorado)

    def catalogo_de(self, jogador: int) -> dict[Casa, TipoEdificio]:
        """Os números de cada edifício de um jogador."""
        return {c: self.dados(c) for c, e in self.edificios.items() if e.dono == jogador}

    def livre(self, casa: Casa) -> bool:
        return casa not in self.edificios and casa not in self.estradas


def estado_inicial(regras: Regras) -> Estado:
    cidade = Cidade(saldo=regras["economia"]["saldo_inicial"])
    return Estado(
        regras=regras,
        turno=1,
        jogador=0,
        cidades=(cidade, cidade),
        edificios={},
        estradas=regras.mapa.ruas_iniciais(),
        rio=float(regras["rio"]["saude_inicial"]),
    )
