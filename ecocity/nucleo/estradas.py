"""Ligação dos edifícios à ponte. Traduz o mapa para um problema de pesquisa."""

from math import inf

from ecocity.nucleo.estado import Estado
from ecocity.nucleo.mapa import Casa, distancia
from ecocity.pesquisa.caminhos import Pesquisa, procurar

# Entre dois caminhos com o mesmo custo, ganha o que constrói menos casas.
DESEMPATE = 0.001


class Terreno:
    """Por onde a estrada de um jogador pode passar e quanto custa cada passo."""

    def __init__(self, estado: Estado, jogador: int):
        custos = estado.regras["ligacao"]
        self.estradas = estado.estradas
        self.mapa = estado.regras.mapa
        self.livres = self.mapa.terreno_de(jogador) - estado.estradas - estado.edificios.keys()
        self.ponte = self.mapa.entrada_da_ponte(jogador)
        self.custo_rua = custos["rua"]
        self.custo_nova = custos["casa_nova"] + DESEMPATE
        self.passo_minimo = min(custos["rua"], custos["casa_nova"])

    def custo(self, casa: Casa) -> float:
        return self.custo_rua if casa in self.estradas else self.custo_nova

    def passaveis(self, casa: Casa) -> list[Casa]:
        return [v for v in self.mapa.vizinhas(casa) if v in self.livres or v in self.estradas]

    def para_a_ponte(self, casa: Casa) -> list[tuple[Casa, float]]:
        """Paga-se a casa onde se entra."""
        return [(v, self.custo(v)) for v in self.passaveis(casa)]

    def a_partir_da_ponte(self, casa: Casa) -> list[tuple[Casa, float]]:
        """O mesmo caminho ao contrário: paga-se a casa de onde se sai."""
        custo = self.custo(casa)
        return [(v, custo) for v in self.passaveis(casa)]

    def heuristica(self, casa: Casa) -> float:
        return self.passo_minimo * distancia(casa, self.ponte)


def procurar_estrada(
    estado: Estado, jogador: int, casa: Casa, algoritmo: str | None = None
) -> Pesquisa:
    """Caminho de ``casa`` até à ponte. Sem ``algoritmo``, usa o de ``ia.toml``."""
    opcoes = estado.regras["pesquisa"]
    terreno = Terreno(estado, jogador)
    return procurar(
        casa,
        lambda c: c == terreno.ponte,
        terreno.para_a_ponte,
        algoritmo or opcoes["algoritmo"],
        terreno.heuristica,
        opcoes["peso_heuristica"],
    )


def casas_novas(estado: Estado, pesquisa: Pesquisa) -> tuple[Casa, ...]:
    """Casas do caminho onde é preciso fazer rua. A primeira é a do edifício e não conta."""
    return tuple(c for c in pesquisa.caminho[1:] if c not in estado.estradas)


def contar_saidas(estado: Estado, jogador: int, ocupada: Casa, ate: float = inf) -> int:
    """Casas livres a que as ruas ainda chegam se se construir em ``ocupada``.

    Com a avenida toda ocupada só sobra a outra margem, e a cidade deixa de crescer.
    Pára de contar quando chega a ``ate``.
    """
    terreno = Terreno(estado, jogador)
    vistas, por_ver, livres = {terreno.ponte, ocupada}, [terreno.ponte], 0
    while por_ver and livres < ate:
        for casa in terreno.passaveis(por_ver.pop()):
            if casa not in vistas:
                vistas.add(casa)
                por_ver.append(casa)
                livres += casa in terreno.livres
    return livres


def contar_casas_novas(estado: Estado, jogador: int) -> dict[Casa, int]:
    """Para cada casa que se pode ligar, quantas casas de rua a estrada constrói."""
    opcoes = estado.regras["pesquisa"]
    terreno = Terreno(estado, jogador)
    # Sem objectivo, o UCS percorre tudo e dá o melhor caminho de todas as casas.
    tudo = procurar(terreno.ponte, lambda _: False, terreno.a_partir_da_ponte, "ucs")
    novas: dict[Casa, int] = {terreno.ponte: 0}
    for casa in tudo.explorados[1:]:
        pai = tudo.anterior[casa]
        novas[casa] = novas[pai] + (pai not in estado.estradas)
    novas = {casa: n for casa, n in novas.items() if casa not in estado.estradas}

    algoritmo, peso = opcoes["algoritmo"], opcoes["peso_heuristica"]
    if algoritmo == "ucs" or (algoritmo == "a_estrela" and peso <= 1):
        return novas
    # Os outros podem dar caminhos piores: é preciso perguntar casa a casa.
    return {c: len(casas_novas(estado, procurar_estrada(estado, jogador, c))) for c in novas}
