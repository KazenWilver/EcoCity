"""O que se mexe além das pessoas: carros, barcos, fumo, pó e festa. Não usa Pygame.

O fumo, o pó e a festa contam o que se passa na cidade. Os carros e os barcos são enfeite:
não entram em nenhuma conta do jogo.
"""

from dataclasses import dataclass, field
from random import Random

from ecocity.interface.ambiente import Ambiente
from ecocity.interface.passeio import Andar, ao_longo
from ecocity.nucleo.estado import Estado
from ecocity.nucleo.mapa import Casa, Zona

FAIXA = 0.17  # do meio da rua ao meio de cada faixa
MS_POR_CASA = 620
MAX_CARROS = 8  # por cidade
MORADORES_POR_CARRO = 5
CRESCER_MS = 420  # quanto demora um edifício a aparecer
FUMO_MS, PO_MS, PAPEL_MS = 2600, 700, 1800
MAX_GRAOS = 320
TEXTO_MS = 2600
RIO_SEM_BARCOS = 35  # com o rio pior do que isto, ninguém pesca

# De onde sai o fumo em cada imagem, em partes do lado, a contar do meio da casa.
CHAMINES = {
    "central_gasoleo_1_0": ((-0.02, 0.65), (0.27, 0.65)),
    "central_gasoleo_1_90": ((0.02, 0.63), (0.05, 0.72)),
    "central_gasoleo_1m_0": ((-0.02, 0.65), (0.27, 0.58)),
    "central_gasoleo_1m_90": ((0.02, 0.63), (0.05, 0.70)),
    "industria_1_0": ((0.01, 0.46), (0.10, 0.53), (0.23, 0.58)),
    "industria_1_90": ((-0.08, 0.67), (0.04, 0.61), (0.15, 0.55)),
    "industria_2_0": ((-0.23, 0.60), (-0.12, 0.55)),
    "industria_2_90": ((-0.08, 0.45), (0.03, 0.51)),
}


@dataclass
class Grao:
    """Uma bola de fumo, um grão de pó ou um papel de festa. Medidas em partes do lado."""

    casa: Casa
    dx: float
    dy: float  # para cima
    vx: float
    vy: float
    raio: float
    cresce: float
    cor: tuple[int, int, int]
    dura: float
    idade: float = 0

    @property
    def parte(self) -> float:
        return self.idade / self.dura


@dataclass
class Carro:
    tipo: str
    rota: list[Casa]  # de onde vem, onde está, para onde vai e a seguir
    parte: float = 0.0

    def andar(self) -> Andar:
        return ao_longo(tuple(self.rota), 1 + self.parte, FAIXA)


@dataclass
class Barco:
    tipo: str
    x: float
    y: float
    de: float
    ate: float
    sentido: int = 1  # 1 desce o rio, −1 sobe


@dataclass
class Flutuante:
    """Umas linhas a subir de um edifício, com ``True`` nas boas notícias."""

    casa: Casa
    linhas: list[tuple[str, bool]]
    dura: float = TEXTO_MS
    idade: float = 0


@dataclass
class Vida:
    acaso: Random = field(default_factory=lambda: Random(7))
    carros: list[Carro] = field(default_factory=list)
    barcos: list[Barco] = field(default_factory=list)
    graos: list[Grao] = field(default_factory=list)
    relogio: float = 0
    ambiente: Ambiente = field(default_factory=Ambiente)
    textos: list[Flutuante] = field(default_factory=list)
    _nascidos: dict[Casa, float] = field(default_factory=dict)
    _vistos: dict[Casa, tuple[str, bool]] | None = None
    _estado: Estado | None = None

    def limpar(self) -> None:
        self.carros, self.barcos, self.graos = [], [], []
        self._nascidos, self._vistos, self._estado = {}, None, None
        self.ambiente, self.textos = Ambiente(), []

    def tamanho(self, casa: Casa) -> float:
        """Quanto do edifício já apareceu. Passa um pouco do certo e volta, como uma mola."""
        if casa not in self._nascidos:
            return 1.0
        t = min(1.0, (self.relogio - self._nascidos[casa]) / CRESCER_MS) - 1
        return max(0.05, 1 + 2.7 * t**3 + 1.7 * t**2)

    def passar_tempo(self, estado: Estado, ms: float, imagens: dict[Casa, str]) -> None:
        """``imagens`` diz que desenho tem cada edifício, para saber onde estão as chaminés."""
        self.relogio += ms
        if estado is not self._estado:
            self._mudou(estado)
        self.ambiente.passar_tempo(ms)
        for texto in self.textos:
            texto.idade += ms
        self.textos = [t for t in self.textos if t.idade < t.dura]
        self._andar_carros(estado, ms)
        self._andar_barcos(ms)
        self._soprar(estado, ms, imagens)
        for grao in self.graos:
            grao.idade += ms
            grao.dx += grao.vx * ms / 1000
            grao.dy += grao.vy * ms / 1000
        self.graos = [g for g in self.graos if g.idade < g.dura][-MAX_GRAOS:]

    # Edifícios que aparecem e desaparecem

    def _mudou(self, estado: Estado) -> None:
        agora = {casa: (e.tipo, e.melhorado) for casa, e in estado.edificios.items()}
        if self._vistos is not None:
            for casa in (c for c in agora if agora[c] != self._vistos.get(c)):
                self._nascidos[casa] = self.relogio
                self._levantar_po(casa, (214, 196, 160))
            for casa in self._vistos.keys() - agora.keys():
                self._levantar_po(casa, (150, 140, 128))
        self._nascidos = {
            c: t for c, t in self._nascidos.items() if self.relogio - t < CRESCER_MS and c in agora
        }
        self._vistos, self._estado = agora, estado
        self.ambiente.mudar(estado)
        self._acertar_carros(estado)
        self._acertar_barcos(estado)

    def _levantar_po(self, casa: Casa, cor: tuple) -> None:
        sorte = self.acaso.uniform
        for _ in range(16):
            lado = sorte(-0.5, 0.5)
            self.graos.append(
                Grao(casa, lado, sorte(-0.12, 0.05), lado * 0.9, sorte(0.1, 0.5),
                     sorte(0.04, 0.09), 0.10, cor, sorte(0.6, 1) * PO_MS)
            )  # fmt: skip

    # Fumo e festa

    def _soprar(self, estado: Estado, ms: float, imagens: dict[Casa, str]) -> None:
        sorte = self.acaso.uniform
        festa = any(e.tipo == "festa" and e.activo(estado.turno) for e in estado.eventos)
        for casa, imagem in imagens.items():
            for dx, dy in CHAMINES.get(imagem, ()):
                if sorte(0, 1) < ms / 330:
                    cinza = round(sorte(96, 150))
                    self.graos.append(
                        Grao(casa, dx, dy, sorte(0.05, 0.13), sorte(0.16, 0.26), 0.035, 0.12,
                             (cinza, cinza, cinza), FUMO_MS)
                    )  # fmt: skip
            alegre = estado.edificios[casa].tipo in ("parque", "comercio")
            if festa and alegre and sorte(0, 1) < ms / 160:
                cor = self.acaso.choice(((244, 92, 82), (255, 208, 80), (92, 190, 236)))
                self.graos.append(
                    Grao(casa, sorte(-0.3, 0.3), 0.35, sorte(-0.1, 0.1), sorte(0.1, 0.35),
                         0.022, 0, cor, PAPEL_MS)
                )  # fmt: skip

    # Carros

    def _acertar_carros(self, estado: Estado) -> None:
        ruas = estado.estradas
        self.carros = [c for c in self.carros if all(casa in ruas for casa in c.rota)]
        moradores = sum(len(cidade.moradores) for cidade in estado.cidades)
        paragens = sum(e.tipo == "paragem" for e in estado.edificios.values())
        quer = {"candongueiro": min(2 * paragens, MAX_CARROS)}
        outros = min(moradores // MORADORES_POR_CARRO, MAX_CARROS)
        for i, tipo in enumerate(("sedan", "taxi", "carrinha")):
            quer[tipo] = (outros + 2 - i) // 3
        for tipo, quantos in quer.items():
            meus = [c for c in self.carros if c.tipo == tipo]
            for carro in meus[quantos:]:
                self.carros.remove(carro)
            for _ in range(quantos - len(meus)):
                if rota := self._rota_nova(ruas):
                    self.carros.append(Carro(tipo, rota, self.acaso.random()))

    def _rota_nova(self, ruas: frozenset[Casa]) -> list[Casa] | None:
        rota = [self.acaso.choice(sorted(ruas))]
        while len(rota) < 4:
            seguinte = self._seguinte(rota, ruas)
            if seguinte is None:
                return None
            rota.append(seguinte)
        return rota

    def _seguinte(self, rota: list[Casa], ruas: frozenset[Casa]) -> Casa | None:
        """Uma rua ao lado, ao acaso. Só volta para trás num beco."""
        x, y = rota[-1]
        lados = [c for c in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)) if c in ruas]
        em_frente = [c for c in lados if len(rota) < 2 or c != rota[-2]]
        return self.acaso.choice(em_frente or lados) if lados else None

    def _andar_carros(self, estado: Estado, ms: float) -> None:
        for carro in self.carros:
            carro.parte += ms / MS_POR_CASA
            while carro.parte >= 1:
                carro.parte -= 1
                carro.rota = [*carro.rota[1:], self._seguinte(carro.rota, estado.estradas)]

    # Barcos

    def _acertar_barcos(self, estado: Estado) -> None:
        mapa = estado.regras.mapa
        if estado.rio < RIO_SEM_BARCOS:
            self.barcos = []
        elif not self.barcos:
            meio, ponte = mapa.colunas / 2, mapa.linha_ponte
            acima, abaixo = (-5.0, ponte - 1.2), (ponte + 2.2, mapa.linhas + 5.0)
            for tipo, (de, ate), x in (
                ("pesca", acima, meio - 0.45),
                ("canoa", abaixo, meio + 0.45),
                ("vela", abaixo, meio - 0.45),
            ):
                self.barcos.append(Barco(tipo, x, self.acaso.uniform(de, ate), de, ate))

    def _andar_barcos(self, ms: float) -> None:
        for barco in self.barcos:
            barco.y += barco.sentido * ms / (4200 if barco.tipo == "canoa" else 3000)
            if not barco.de <= barco.y <= barco.ate:
                barco.sentido = -1 if barco.y > barco.ate else 1


def e_margem(estado: Estado, casa: Casa) -> bool:
    return estado.regras.mapa.zona(casa) is Zona.MARGEM
