"""As jogadas que vale a pena comparar: a lógica diz o quê, o CSP diz onde."""

from collections.abc import Collection, Iterator
from itertools import islice

from ecocity.agentes.registo import PlanoDoRival
from ecocity.agentes.sitios import Sitios
from ecocity.csp.plano_urbano import montar
from ecocity.csp.resolvedor import resolver
from ecocity.logica.conhecimento import EVITA, Base
from ecocity.logica.conselheiro import Parecer, aconselhar
from ecocity.nucleo.accoes import Accao, Construir, Demolir, Melhorar, Poupar
from ecocity.nucleo.balanco import balanco
from ecocity.nucleo.estado import Estado

CASA = "habitacao"


def planear(estado: Estado, parecer: Parecer, sitios: Sitios) -> PlanoDoRival | None:
    """Os próximos edifícios que a lógica pede, juntos no mapa. Tira o último até caberem."""
    opcoes = estado.regras["csp"]
    ajudas = {nome: opcoes[nome] for nome in ("mrv", "forward_checking", "ac3", "max_nos")}
    pedidos = tuple(c.tipo for c in parecer.a_construir)[: opcoes["max_edificios"]]
    nos = retrocessos = 0
    for quantos in range(len(pedidos), 0, -1):
        tipos = pedidos[:quantos]
        plano = montar(estado, estado.jogador, tipos, pontos=sitios.pontos)
        resposta = resolver(plano.problema, **ajudas)
        nos += resposta.nos
        retrocessos += resposta.retrocessos
        if resposta.solucao is not None:
            casas = tuple(resposta.solucao[i] for i in range(quantos))
            return PlanoDoRival(tipos, casas, len(pedidos) - quantos, nos, retrocessos)
    return None


def tipos_a_pagar(
    estado: Estado, parecer: Parecer, esperados: Collection[str] = ()
) -> tuple[list[str], list[str]]:
    """Os edifícios que se podem pagar: os que a lógica pede, por ordem, e os outros.

    Os ``esperados`` de quem joga passam à frente, mesmo que a lógica não os aconselhe.
    """
    saldo, catalogo = estado.cidades[estado.jogador].saldo, estado.regras.edificios
    evitar = {c.tipo for c in parecer.conselhos if c.grau == EVITA}
    pagaveis = [t for t in catalogo if catalogo[t].custo <= saldo]
    pedidos = [c.tipo for c in parecer.a_construir if c.tipo in pagaveis]
    gostos = [t for t in esperados if t in pagaveis and t not in pedidos]
    pedidos = sorted([*pedidos, *gostos], key=lambda t: t not in esperados)
    return pedidos, [t for t in pagaveis if t not in pedidos and t not in evitar]


def _demolir(estado: Estado, sitios: Sitios) -> list[Demolir]:
    """O edifício próprio que mais polui o ar das habitações, se houver."""
    meus = [casa for casa, _ in estado.do_jogador(estado.jogador)]
    pior = max(meus, key=sitios.estraga, default=None)
    return [Demolir(pior)] if pior and sitios.estraga(pior) > 0 else []


def melhorias(estado: Estado, parecer: Parecer, sitios: Sitios) -> Iterator[Melhorar]:
    """Uma por tipo de edifício: primeiro as que a lógica aconselha, depois as outras."""
    pedidas = [c.tipo for c in parecer.a_melhorar]
    for tipo in (*pedidas, *(t for t in estado.regras.melhorias if t not in pedidas)):
        yield from (Melhorar(casa) for casa in sitios.por_melhorar(tipo)[:1])


def gerar(
    estado: Estado,
    parecer: Parecer,
    sitios: Sitios,
    plano: PlanoDoRival | None = None,
    esperados: Collection[str] = (),
) -> list[Accao]:
    """As jogadas por ordem de interesse. Poupar entra sempre, em último."""
    opcoes = estado.regras["minimax"]
    no_plano = dict(zip(plano.tipos, plano.casas, strict=True)) if plano else {}

    def casas_para(tipo: str) -> Iterator[Construir]:
        """Primeiro a casa do plano. Nunca uma que tranque a cidade."""
        for casa in sorted(sitios.melhores(tipo), key=lambda c: c != no_plano.get(tipo)):
            if not sitios.tranca(casa):
                yield Construir(tipo, casa)

    def construcoes() -> Iterator[Construir]:
        """O que a lógica pede, em vários sítios. Depois, os outros edifícios."""
        pedidos, outros = tipos_a_pagar(estado, parecer, esperados)
        if not balanco(estado, estado.jogador).lugares:
            # Sem gente o IDS é sempre zero: sem esta jogada, poupar ganhava a todas as outras.
            pagavel = estado.cidades[estado.jogador].saldo >= estado.regras.edificios[CASA].custo
            pedidos = [CASA] * pagavel + [t for t in pedidos if t != CASA]
            outros = [t for t in outros if t != CASA]
        por_tipo = [casas_para(tipo) for tipo in pedidos]
        for _ in range(opcoes["casas_por_tipo"]):
            for casas in por_tipo:
                yield from islice(casas, 1)
        sobras = [c for tipo in outros for c in islice(casas_para(tipo), 1)]
        yield from sorted(sobras, key=lambda c: -sitios.pontos(c.tipo, c.casa))

    fixas = [
        *islice(melhorias(estado, parecer, sitios), opcoes["max_melhorias"]),
        *_demolir(estado, sitios),
        Poupar(),
    ]
    lugares = max(0, opcoes["max_candidatas"] - len(fixas))
    return [*islice(construcoes(), lugares), *fixas]


def imaginar(estado: Estado, base: Base, esperados: Collection[str] = ()) -> list[Accao]:
    """As de um estado que o Minimax imagina: sem o plano conjunto, que é mais lento.

    ``esperados`` são os edifícios preferidos de quem joga, se o estilo for conhecido.
    """
    if "candidatas" not in estado.memo:
        parecer = aconselhar(estado, estado.jogador, base)
        estado.memo["candidatas"] = gerar(estado, parecer, Sitios(estado), esperados=esperados)
    return estado.memo["candidatas"]
