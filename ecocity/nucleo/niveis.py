"""Os níveis: o que cada um muda nas regras e o que é preciso para o passar."""

from collections.abc import Iterable
from dataclasses import asdict, dataclass, field

from ecocity.configuracao import ErroConfiguracao, carregar
from ecocity.nucleo.estado import Estado
from ecocity.nucleo.eventos import Evento, marcar
from ecocity.nucleo.indicadores import combinar, indicadores
from ecocity.nucleo.regras import INDICADORES, Regras, validar_desafio
from ecocity.nucleo.simulacao import FALENCIA, FIM_DOS_TURNOS

RIO, IDS, PIOR = "rio", "ids", "pior"
SECCOES_DO_NIVEL = (
    *("partida", "economia", "procura", "rio", "ar", "distancias", "trajectos"),
    *("desafio", "forcas"),  # quem começa com uma cidade feita tem outra curva normal
)


@dataclass(frozen=True)
class Meta:
    """Uma parte do objectivo: uma nota mínima no fim da partida."""

    area: str  # um indicador, ``rio``, ``ids`` ou ``pior``
    minimo: int


@dataclass(frozen=True)
class Nivel:
    id: str
    nome: str
    ensina: str
    descricao: str
    licao: str  # o que se diz no fim
    turnos: int
    rival: str
    objectivo: tuple[Meta, ...]
    forca: dict | None = None  # ``None``: ajusta-se à pessoa, se o rival for o Minimax
    regras: dict[str, dict] = field(default_factory=dict)
    eventos: dict | None = None
    equipa: bool = False  # as duas cidades ganham ou perdem juntas
    mundos: dict[str, dict] = field(default_factory=dict)  # por estilo; vazio: mapa normal
    guia: bool = False  # se tem o tutorial

    def preparar(self, regras: Regras) -> Regras:
        """As regras do jogo com as mudanças deste nível."""
        partida = {"turnos": self.turnos} | self.regras.get("partida", {})
        return regras.com(self.regras | {"partida": partida})

    def agenda(self, regras: Regras, semente: int, desafio: float) -> tuple[Evento, ...]:
        """Os eventos da partida. Quanto maior o desafio, mais são."""
        if self.eventos is None:
            return ()
        menos, mais = self.eventos["quantos"]
        quantos = round(menos + (mais - menos) * desafio)
        return marcar(regras, self.eventos["tipos"], quantos, semente)

    def medir(self, estado: Estado, jogador: int) -> list[tuple[Meta, float]]:
        """Cada meta e quanto vale agora. Em equipa, conta a cidade mais fraca."""
        quem = (0, 1) if self.equipa else (jogador,)
        notas = [_notas(estado, j) for j in quem]
        return [(meta, min(n[meta.area] for n in notas)) for meta in self.objectivo]

    def cumprido(self, estado: Estado, jogador: int) -> bool:
        # Arredonda-se como no ecrã: 59,96 lê-se 60,0 e conta como 60.
        return all(round(valor, 1) >= m.minimo for m, valor in self.medir(estado, jogador))

    def passou(self, estado: Estado, jogador: int) -> bool:
        """Contra um rival é preciso vencer e cumprir o objectivo. Em equipa, só cumprir."""
        resultado = estado.resultado
        if resultado is None:
            return False
        if self.equipa:
            return resultado.motivo == FIM_DOS_TURNOS and self.cumprido(estado, jogador)
        if resultado.vencedor != jogador:
            return False
        # Se o rival foi à falência a meio, não houve tempo para cumprir.
        return resultado.motivo == FALENCIA or self.cumprido(estado, jogador)


def _notas(estado: Estado, jogador: int) -> dict[str, float]:
    valores = indicadores(estado, jogador)
    notas = asdict(valores)
    return notas | {
        RIO: estado.rio,
        IDS: combinar(valores, **estado.regras["ids"]),
        PIOR: min(notas.values()),
    }


def _validar(nivel: Nivel, regras: Regras, rivais: Iterable[str]) -> None:
    onde = f"niveis.toml, nível {nivel.id}"
    if type(nivel.turnos) is not int or nivel.turnos < 1:
        raise ErroConfiguracao(f"{onde}: turnos tem de ser um inteiro, 1 ou mais")
    if nivel.rival not in rivais:
        raise ErroConfiguracao(f"{onde}: não existe o rival {nivel.rival!r}")
    if not nivel.objectivo:
        raise ErroConfiguracao(f"{onde}: falta o objectivo")
    for meta in nivel.objectivo:
        if meta.area not in (*INDICADORES, RIO, IDS, PIOR):
            raise ErroConfiguracao(f"{onde}: o objectivo não aceita {meta.area!r}")
        if type(meta.minimo) not in (int, float) or not 0 < meta.minimo <= 100:
            raise ErroConfiguracao(f"{onde}: {meta.area} tem de ser um número, de 1 a 100")
    for seccao, valores in nivel.regras.items():
        estranhos = set(valores) - set(regras.dados.get(seccao, {}))
        if seccao not in SECCOES_DO_NIVEL or estranhos:
            nome = min(estranhos) if estranhos else seccao
            raise ErroConfiguracao(f"{onde}: as regras não têm {nome!r}")
    if nivel.forca is not None:
        certa = set(nivel.forca) == {"profundidade", "folga"} and all(
            type(v) in (int, float) and v >= 0 for v in nivel.forca.values()
        )
        if (
            not certa
            or type(nivel.forca["profundidade"]) is not int
            or not nivel.forca["profundidade"]
        ):
            raise ErroConfiguracao(
                f"{onde}: a força tem profundidade (inteiro, 1 ou mais) e folga (0 ou mais)"
            )
    try:
        validar_desafio(nivel.preparar(regras))
    except ErroConfiguracao as erro:
        raise ErroConfiguracao(f"{onde}: {erro}") from erro
    if nivel.mundos and set(nivel.mundos) != set(regras["estilos"]):
        raise ErroConfiguracao(f"{onde}: tem de haver um mundo para cada estilo")
    for estilo, mundo in nivel.mundos.items():
        if set(mundo) != {"frase", "herda", "falta", "rio"}:
            raise ErroConfiguracao(f"{onde}, {estilo}: os campos são frase, herda, falta e rio")
        if estranhos := {*mundo["herda"], *mundo["falta"]} - set(regras.edificios):
            raise ErroConfiguracao(f"{onde}, {estilo}: não existe o edifício {min(estranhos)!r}")
    if nivel.eventos is not None:
        tipos, quantos = (nivel.eventos.get(c) for c in ("tipos", "quantos"))
        if not isinstance(tipos, list) or not tipos or set(tipos) - set(regras.eventos):
            raise ErroConfiguracao(f"{onde}: tipos tem de ser uma lista de eventos que existem")
        certo = isinstance(quantos, list) and [type(q) for q in quantos] == [int, int]
        if not certo or not 0 <= quantos[0] <= quantos[1]:
            raise ErroConfiguracao(f"{onde}: quantos tem de ser [menos, mais]")


def carregar_niveis(regras: Regras, rivais: Iterable[str]) -> dict[str, Nivel]:
    """Pela ordem do ficheiro. ``rivais`` são os agentes que existem."""
    niveis = {}
    for id_, dados in carregar("niveis").items():
        try:
            metas = tuple(Meta(a, m) for a, m in dados["objectivo"].items())
            niveis[id_] = Nivel(id=id_, **dados | {"objectivo": metas})
        except (KeyError, TypeError, AttributeError) as erro:
            raise ErroConfiguracao(f"niveis.toml, nível {id_}: {erro}") from erro
        _validar(niveis[id_], regras, rivais)
    return niveis
