"""Os mapas de calor: o ar, a água e os transportes, casa a casa. Não usa Pygame.

Mostram os mesmos números com que o jogo faz as contas dos indicadores.
"""

from collections import Counter

from ecocity.agentes.cidadao import bairros
from ecocity.nucleo.estado import Estado
from ecocity.nucleo.mapa import Casa, Zona

AR, AGUA, TRANSPORTES = "ar", "agua", "transportes"
MAPAS = {
    AR: ("Ar e verde", "se uma casa ficasse aqui, que ar e que parques teria"),
    AGUA: ("Água", "o rio, e se cada edifício recebe a que gasta"),
    TRANSPORTES: ("Transportes", "como é o trajecto de quem vive em cada casa"),
}
DO_INDICADOR = {"espacos_verdes": AR, "agua": AGUA, "transportes": TRANSPORTES}


def _ar(estado: Estado) -> dict[Casa, float]:
    mapa, valores = estado.regras.mapa, {}
    for jogador in (0, 1):
        cidade = bairros(estado, jogador)
        for x in range(mapa.colunas):
            if (x < mapa.colunas / 2) is not (jogador == 0):
                continue
            for y in range(mapa.linhas):
                if mapa.zona((x, y)) is not Zona.RIO:
                    valores[x, y] = cidade.ar_verde((x, y))
    return valores


def _agua(estado: Estado) -> dict[Casa, float]:
    mapa = estado.regras.mapa
    valores = {
        (x, y): estado.rio / 100
        for x in range(mapa.colunas)
        for y in range(mapa.linhas)
        if mapa.zona((x, y)) is Zona.RIO
    }
    for jogador in (0, 1):
        chega = bairros(estado, jogador).contas.cobertura_agua
        valores |= {casa: chega for casa, _ in estado.do_jogador(jogador)}
    return valores


def _transportes(estado: Estado) -> dict[Casa, float]:
    """As casas pela nota do trajecto. Quem não sai de casa conta zero."""
    valores: dict[Casa, float] = {}
    for jogador in (0, 1):
        notas, pessoas = Counter(), Counter()
        moradores = estado.cidades[jogador].moradores
        for cidadao, decisao in zip(moradores, bairros(estado, jogador).decisoes, strict=True):
            notas[cidadao.habitacao] += decisao.escolhida.notas["trajecto"]
            pessoas[cidadao.habitacao] += 1
        valores |= {casa: notas[casa] / quantas for casa, quantas in pessoas.items()}
    return valores


def passagens(estado: Estado) -> dict[Casa, int]:
    """Quantas pessoas passam em cada casa a caminho do seu destino, sem contar a chegada."""
    conta: Counter[Casa] = Counter()
    for jogador in (0, 1):
        for decisao in bairros(estado, jogador).decisoes:
            if destino := decisao.escolhida.destino:
                conta.update(destino.caminho[1:-1])
    return dict(conta)


def valores(estado: Estado, qual: str) -> dict[Casa, float]:
    """De 0 (mau) a 1 (bom), só nas casas em que faz sentido."""
    return {AR: _ar, AGUA: _agua, TRANSPORTES: _transportes}[qual](estado)


def animo(estado: Estado) -> dict[Casa, float]:
    """A satisfação média de quem vive em cada habitação. As vazias não entram."""
    casas: dict[Casa, list[float]] = {}
    for jogador in (0, 1):
        moradores = estado.cidades[jogador].moradores
        for cidadao, decisao in zip(moradores, bairros(estado, jogador).decisoes, strict=True):
            casas.setdefault(cidadao.habitacao, []).append(decisao.escolhida.utilidade)
    return {casa: sum(notas) / len(notas) for casa, notas in casas.items()}
