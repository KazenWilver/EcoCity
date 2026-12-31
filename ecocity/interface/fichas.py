"""O que a sessão mostra ao ecrã: pequenas fichas que não mudam. Não usa Pygame."""

from dataclasses import dataclass

from ecocity.agentes.cidadao import Decisao, bairros
from ecocity.agentes.registo import RegistoDecisao
from ecocity.nucleo.accoes import Accao, Poupar
from ecocity.nucleo.balanco import Balanco
from ecocity.nucleo.estado import Cidadao, Estado
from ecocity.nucleo.indicadores import Indicadores, combinar, indicadores
from ecocity.nucleo.mapa import Casa
from ecocity.nucleo.regras import Perfil
from ecocity.nucleo.simulacao import receita
from ecocity.pesquisa.caminhos import Pesquisa

HUMANO, RIVAL = 0, 1
DEMOLIR = "demolir"
MELHORAR = "melhorar"
NO_QUE_HA = (MELHORAR, DEMOLIR)  # escolhem-se edifícios que já existem
POUPAR = "poupar"
PLANEAR = "planear"
CONSELHEIRO = "conselheiro"


@dataclass(frozen=True)
class Resumo:
    """Números de uma cidade que o ecrã mostra. Calculam-se uma vez por jogada."""

    indicadores: Indicadores
    ids: float
    balanco: Balanco
    empregados: int
    procuram_emprego: int
    sairam: int
    receita: int


@dataclass(frozen=True)
class Jogada:
    turno: int
    jogador: int
    texto: str
    casa: Casa | None
    registo: RegistoDecisao | None = None  # como decidiu; ``None`` se foi o humano
    accao: Accao = Poupar()


@dataclass(frozen=True)
class Previsao:
    """O que acontece se o jogador clicar nesta casa."""

    legal: bool
    texto: str
    estrada: tuple[Casa, ...] = ()


@dataclass(frozen=True)
class Medida:
    """O que um algoritmo faria para ligar uma casa à ponte."""

    algoritmo: str
    em_uso: bool
    pesquisa: Pesquisa
    casas_novas: int
    moedas: int


@dataclass(frozen=True)
class Quem:
    """Identifica um cidadão durante toda a partida."""

    jogador: int
    numero: int


@dataclass(frozen=True)
class Ficha:
    """O Raio-X de um cidadão."""

    quem: Quem
    nome: str
    perfil: Perfil
    cidadao: Cidadao
    decisao: Decisao


@dataclass(frozen=True)
class MetaVista:
    """Uma parte do objectivo do nível, como o ecrã a mostra."""

    area: str
    texto: str  # ``Rio 65``
    minimo: int
    valor: float
    cumprida: bool


@dataclass(frozen=True)
class Desfecho:
    titulo: str
    explicacao: str
    licao: str = ""


def resumir(estado: Estado, jogador: int) -> Resumo:
    notas, cidade = indicadores(estado, jogador), bairros(estado, jogador)
    return Resumo(
        indicadores=notas,
        ids=combinar(notas, **estado.regras["ids"]),
        balanco=cidade.contas,
        empregados=cidade.empregados,
        procuram_emprego=cidade.procuram_emprego,
        sairam=estado.cidades[jogador].sairam,
        receita=receita(estado, jogador),
    )
