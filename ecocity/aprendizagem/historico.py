"""O que uma cidade fez até agora, resumido nos números que o modelo lê."""

from collections import Counter
from dataclasses import asdict

from ecocity.logica.conhecimento import Base
from ecocity.logica.conselheiro import aconselhar
from ecocity.nucleo.accoes import Accao, Construir, Demolir, Melhorar
from ecocity.nucleo.estado import Estado
from ecocity.nucleo.indicadores import Indicadores, indicadores

# Mudar estes grupos muda o que o modelo aprendeu: é preciso treinar outra vez.
AREAS = {
    "habitacao": ("habitacao",),
    "comercio": ("comercio",),
    "poluentes": ("industria", "central_gasoleo"),
    "energia_limpa": ("parque_solar",),
    "agua": ("eta",),
    "verde": ("parque", "reciclagem"),
    "servicos": ("escola", "clinica"),
    "mobilidade": ("paragem",),
}
AREA_DE = {tipo: area for area, tipos in AREAS.items() for tipo in tipos}
POUPAR, DEMOLIR = "poupar", "demolir"
JOGADAS = (*AREAS, POUPAR, DEMOLIR)
# Construir o que o Willfredy não pedia mostra o gosto. O que ele pedia, qualquer um fazia.
GOSTOS = {
    "economia": ("comercio", "poluentes"),
    "ambiente": ("verde", "energia_limpa"),
    "pessoas": ("servicos", "mobilidade"),
}
GOSTO_DE = {area: gosto for gosto, areas in GOSTOS.items() for area in areas}
INDICADORES = tuple(Indicadores.__dataclass_fields__)

# A ordem é a das colunas do modelo.
ENTRADAS = (
    *(f"jogadas_{nome}" for nome in JOGADAS),
    *(f"por_gosto_{nome}" for nome in GOSTOS),
    "saldo_medio",
    "poluicao_media",
    *(f"pior_{nome}" for nome in INDICADORES),
)


def _tipo(estado: Estado, accao: Accao) -> str | None:
    """O edifício em que se gastou a jogada. Melhorar mostra o mesmo gosto que construir."""
    match accao:
        case Construir(tipo, _):
            return tipo
        case Melhorar(casa):
            return estado.edificios[casa].tipo
    return None


def _grupo(estado: Estado, accao: Accao) -> str:
    match accao:
        case Construir() | Melhorar():
            return AREA_DE[_tipo(estado, accao)]
        case Demolir():
            return DEMOLIR
        case _:
            return POUPAR


class Historico:
    """Observa uma cidade durante a partida. Nunca usa o IDS nem quem ganhou."""

    def __init__(self, jogador: int, base: Base):
        self.jogador, self.base = jogador, base
        self.turnos = 0  # os que já acabaram
        self._jogadas: Counter[str] = Counter()
        self._gostos: Counter[str] = Counter()
        self._piores: Counter[str] = Counter()
        self._saldo = self._poluicao = 0

    def observar(self, antes: Estado, accao: Accao, depois: Estado) -> None:
        """Conta uma jogada, de qualquer das cidades. No fim do turno, mede a cidade."""
        if antes.jogador == self.jogador:
            grupo = _grupo(antes, accao)
            self._jogadas[grupo] += 1
            if grupo in GOSTO_DE and not self._pedido(antes, accao):
                self._gostos[GOSTO_DE[grupo]] += 1
        if antes.jogador == 1:
            self._medir(depois)

    def _pedido(self, estado: Estado, accao: Accao) -> bool:
        parecer = aconselhar(estado, self.jogador, self.base)
        return any(c.tipo == _tipo(estado, accao) for c in parecer.a_seguir)

    def _medir(self, estado: Estado) -> None:
        self.turnos += 1
        self._saldo += estado.cidades[self.jogador].saldo
        emissoes = (d.poluicao for d in estado.catalogo_de(self.jogador).values())
        self._poluicao += sum(e for e in emissoes if e > 0)
        notas = asdict(indicadores(estado, self.jogador))
        pior = min(notas, key=notas.get)
        if notas[pior] < max(notas.values()):  # sem moradores, estão todos a zero
            self._piores[pior] += 1

    @property
    def entradas(self) -> tuple[float, ...]:
        """Os valores de ``ENTRADAS``. Só fazem sentido depois do primeiro turno."""
        turnos = max(1, self.turnos)
        jogadas = max(1, self._jogadas.total())
        return (
            *(self._jogadas[nome] / jogadas for nome in JOGADAS),
            *(self._gostos[nome] / jogadas for nome in GOSTOS),
            self._saldo / turnos,
            self._poluicao / turnos,
            *(self._piores[nome] / turnos for nome in INDICADORES),
        )
