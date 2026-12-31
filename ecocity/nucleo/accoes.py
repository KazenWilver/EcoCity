"""Acções de um presidente. O estado só muda por ``aplicar_accao``."""

from dataclasses import dataclass, field, replace

from ecocity.agentes.populacao import demolir_habitacao, povoar
from ecocity.nucleo.estado import Edificio, Estado
from ecocity.nucleo.estradas import casas_novas, contar_casas_novas, procurar_estrada
from ecocity.nucleo.mapa import Casa, Zona
from ecocity.nucleo.regras import Melhoria
from ecocity.nucleo.simulacao import viver_turno
from ecocity.pesquisa.caminhos import Pesquisa


@dataclass(frozen=True)
class Construir:
    tipo: str
    casa: Casa


@dataclass(frozen=True)
class Demolir:
    casa: Casa


@dataclass(frozen=True)
class Melhorar:
    casa: Casa


@dataclass(frozen=True)
class Poupar:
    pass


Accao = Construir | Melhorar | Demolir | Poupar


class AccaoIlegal(Exception):
    """A acção não é permitida. A mensagem diz o motivo ao jogador."""


@dataclass(frozen=True)
class Obra:
    """O que uma construção custa, com a estrada incluída."""

    estrada: tuple[Casa, ...]
    custo: int
    pesquisa: Pesquisa = field(repr=False, compare=False)


def planear_obra(estado: Estado, accao: Construir) -> Obra:
    """Estrada e custo de uma construção. Lança ``AccaoIlegal`` se não for possível."""
    regras, casa = estado.regras, accao.casa
    if accao.tipo not in regras.edificios:
        raise AccaoIlegal(f"Não existe o edifício {accao.tipo!r}")
    if not regras.mapa.contem(casa):
        raise AccaoIlegal("Essa casa fica fora do mapa")
    if regras.mapa.zona(casa) is Zona.RIO:
        raise AccaoIlegal("Não se constrói no rio")
    if not regras.mapa.pode_construir(estado.jogador, casa):
        raise AccaoIlegal("Essa casa é do distrito do adversário")
    if not estado.livre(casa):
        raise AccaoIlegal("Essa casa já está ocupada")

    pesquisa = procurar_estrada(estado, estado.jogador, casa)
    if pesquisa.caminho is None:
        raise AccaoIlegal("Não há caminho livre até à estrada")
    estrada = casas_novas(estado, pesquisa)
    custo = regras.edificios[accao.tipo].custo
    custo += regras["economia"]["custo_estrada"] * len(estrada)
    saldo = estado.cidades[estado.jogador].saldo
    if custo > saldo:
        raise AccaoIlegal(f"Custa {custo} moedas e só tens {saldo}")
    return Obra(estrada, custo, pesquisa)


def _construir(estado: Estado, accao: Construir) -> Estado:
    obra = planear_obra(estado, accao)
    cidades = list(estado.cidades)
    cidade = cidades[estado.jogador]
    cidades[estado.jogador] = replace(cidade, saldo=cidade.saldo - obra.custo)
    novo = replace(
        estado,
        cidades=tuple(cidades),
        edificios={**estado.edificios, accao.casa: Edificio(accao.tipo, estado.jogador)},
        estradas=estado.estradas.union(obra.estrada),
    )
    # Uma habitação nova enche-se logo, se houver procura.
    return povoar(novo, estado.jogador) if estado.regras.edificios[accao.tipo].moradores else novo


def planear_melhoria(estado: Estado, casa: Casa) -> Melhoria:
    """A melhoria do edifício desta casa. Lança ``AccaoIlegal`` se não for possível."""
    edificio = estado.edificios.get(casa)
    if edificio is None:
        raise AccaoIlegal("Não há nenhum edifício nessa casa")
    if edificio.dono != estado.jogador:
        raise AccaoIlegal("Esse edifício é do adversário")
    if edificio.melhorado:
        raise AccaoIlegal("Esse edifício já está melhorado")
    if (melhoria := estado.regras.melhorias.get(edificio.tipo)) is None:
        raise AccaoIlegal("Esse edifício não tem melhoria")
    saldo = estado.cidades[estado.jogador].saldo
    if melhoria.custo > saldo:
        raise AccaoIlegal(f"Custa {melhoria.custo} moedas e só tens {saldo}")
    return melhoria


def _melhorar(estado: Estado, accao: Melhorar) -> Estado:
    melhoria, edificio = planear_melhoria(estado, accao.casa), estado.edificios[accao.casa]
    cidades = list(estado.cidades)
    cidade = cidades[estado.jogador]
    cidades[estado.jogador] = replace(cidade, saldo=cidade.saldo - melhoria.custo)
    novo = replace(
        estado,
        cidades=tuple(cidades),
        edificios={**estado.edificios, accao.casa: replace(edificio, melhorado=True)},
    )
    return povoar(novo, estado.jogador) if melhoria.dados.moradores else novo


def _demolir(estado: Estado, accao: Demolir) -> Estado:
    edificio = estado.edificios.get(accao.casa)
    if edificio is None:
        raise AccaoIlegal("Não há nenhum edifício nessa casa")
    if edificio.dono != estado.jogador:
        raise AccaoIlegal("Esse edifício é do adversário")
    if estado.regras.edificios[edificio.tipo].moradores:
        return demolir_habitacao(estado, estado.jogador, accao.casa)
    return replace(estado, edificios={c: e for c, e in estado.edificios.items() if c != accao.casa})


def so_a_accao(estado: Estado, accao: Accao) -> Estado:
    """O que a jogada muda por si, antes de a cidade viver o turno."""
    if estado.resultado:
        raise AccaoIlegal("A partida já acabou")
    estado = replace(estado, dias=dict(estado.dias))  # cada futuro com os seus dias
    match accao:
        case Construir():
            return _construir(estado, accao)
        case Melhorar():
            return _melhorar(estado, accao)
        case Demolir():
            return _demolir(estado, accao)
        case Poupar():
            return estado
        case _:
            raise TypeError(f"Acção desconhecida: {accao!r}")


def aplicar_accao(estado: Estado, accao: Accao) -> Estado:
    """Devolve um estado novo. Depois do jogador 2, a cidade vive um turno."""
    novo = so_a_accao(estado, accao)
    return replace(novo, jogador=1) if estado.jogador == 0 else viver_turno(novo)


def accoes_legais(estado: Estado) -> list[Accao]:
    """Todas as acções permitidas."""
    if estado.resultado:
        return []
    legais: list[Accao] = [Poupar()]
    legais += [Demolir(casa) for casa, _ in estado.do_jogador(estado.jogador)]

    saldo, melhorias = estado.cidades[estado.jogador].saldo, estado.regras.melhorias
    legais += [
        Melhorar(casa)
        for casa, tipo in estado.do_jogador(estado.jogador)
        if tipo in melhorias
        and not estado.edificios[casa].melhorado
        and melhorias[tipo].custo <= saldo
    ]
    custo_estrada = estado.regras["economia"]["custo_estrada"]
    for casa, novas in contar_casas_novas(estado, estado.jogador).items():
        disponivel = saldo - custo_estrada * novas
        legais += [
            Construir(tipo.id, casa)
            for tipo in estado.regras.edificios.values()
            if tipo.custo <= disponivel
        ]
    return legais
