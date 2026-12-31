"""O classificador já treinado: lê o ficheiro, prevê o estilo e diz o que pesou.

O treino está em ``treino.py`` e usa o scikit-learn. Aqui só há contas simples.
"""

import json
from collections.abc import Sequence
from dataclasses import dataclass
from math import exp
from pathlib import Path

from ecocity.aprendizagem.historico import ENTRADAS, Historico
from ecocity.configuracao import RAIZ

FICHEIRO = RAIZ / "modelos" / "estilo.json"
VERSAO = 2  # muda quando o formato do ficheiro muda
ARVORE = "arvore"
NA_DUVIDA = "equilibrado"  # o estilo que não faz o rival contar com nada


@dataclass(frozen=True)
class EstiloPrevisto:
    """A resposta do modelo sobre uma cidade."""

    probabilidades: dict[str, float]
    turno: int  # quantos turnos completos observou
    duvida: float = 0.0  # abaixo desta certeza, a resposta é ``NA_DUVIDA``

    @property
    def estilo(self) -> str:
        melhor = max(self.probabilidades, key=self.probabilidades.get)
        return melhor if self.probabilidades[melhor] >= self.duvida else NA_DUVIDA

    @property
    def confianca(self) -> float:
        return self.probabilidades[self.estilo]


@dataclass(frozen=True)
class Sinal:
    """Quanto uma entrada ajudou à resposta."""

    entrada: str
    valor: float
    normal: float  # a média nas partidas de treino
    peso: float  # probabilidade que se perdia se o valor fosse o normal


def _descer(nos: list[dict], entradas: Sequence[float]) -> list[float]:
    """Segue as perguntas da árvore até uma folha."""
    no = nos[0]
    while "entrada" in no:
        menor = entradas[ENTRADAS.index(no["entrada"])] <= no["limite"]
        no = nos[no["sim"] if menor else no["nao"]]
    return no["probabilidades"]


def _propagar(parametros: dict, entradas: Sequence[float]) -> list[float]:
    """Rede de camadas. A regressão logística é uma rede sem camadas escondidas."""
    escala = zip(entradas, parametros["medias"], parametros["desvios"], strict=True)
    sinais = [(valor - media) / desvio for valor, media, desvio in escala]
    *escondidas, saida = parametros["camadas"]
    for camada in escondidas:
        sinais = [max(0.0, s) for s in _somar(camada, sinais)]  # ReLU
    somas = _somar(saida, sinais)
    exponenciais = [exp(s - max(somas)) for s in somas]  # softmax
    return [e / sum(exponenciais) for e in exponenciais]


def _somar(camada: dict, sinais: list[float]) -> list[float]:
    return [
        vies + sum(p * s for p, s in zip(pesos, sinais, strict=True))
        for pesos, vies in zip(camada["pesos"], camada["vieses"], strict=True)
    ]


class Modelo:
    def __init__(self, dados: dict):
        self.dados = dados
        self.tipo: str = dados["escolhido"]
        self.estilos: list[str] = dados["estilos"]
        self.primeiro_turno: int = min(dados["registos"])
        self.duvida: float = dados["duvida"]
        self._parametros = dados["parametros"]
        self._normais: list[float] = dados["normais"]

    def probabilidades(self, entradas: Sequence[float]) -> dict[str, float]:
        contas = _descer if self.tipo == ARVORE else _propagar
        return dict(zip(self.estilos, contas(self._parametros, entradas), strict=True))

    def prever(self, historico: Historico) -> EstiloPrevisto | None:
        """``None`` enquanto há menos turnos do que no exemplo mais curto do treino."""
        if historico.turnos < self.primeiro_turno:
            return None
        return EstiloPrevisto(
            self.probabilidades(historico.entradas), historico.turnos, self.duvida
        )

    def explicar(self, entradas: Sequence[float], quantos: int = 2) -> list[Sinal]:
        """As entradas que mais pesaram: troca cada uma pelo valor normal e vê o que se perde."""
        antes = self.probabilidades(entradas)
        estilo = EstiloPrevisto(antes, 0, self.duvida).estilo
        sinais = []
        for i, (nome, normal) in enumerate(zip(ENTRADAS, self._normais, strict=True)):
            trocadas = [*entradas[:i], normal, *entradas[i + 1 :]]
            peso = antes[estilo] - self.probabilidades(trocadas)[estilo]
            sinais.append(Sinal(nome, entradas[i], normal, peso))
        sinais.sort(key=lambda s: -s.peso)
        return [s for s in sinais[:quantos] if s.peso > 0.005]


def carregar_modelo(ficheiro: Path = FICHEIRO) -> Modelo | None:
    """``None`` se o ficheiro faltar, estiver estragado ou for de outra versão."""
    try:
        dados = json.loads(ficheiro.read_text(encoding="utf-8"))
        if dados["versao"] != VERSAO or dados["entradas"] != list(ENTRADAS):
            return None
        modelo = Modelo(dados)
        modelo.explicar(modelo._normais)  # apanha já um ficheiro incompleto
    except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError):
        return None
    return modelo
