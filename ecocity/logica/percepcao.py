"""Os sensores da Kianda: transformam os números de uma cidade em factos."""

from ecocity.agentes.cidadao import Bairros, bairros
from ecocity.logica.termos import Atomo, facto
from ecocity.nucleo.ambiente import qualidade_ar, rio_seguinte
from ecocity.nucleo.estado import Estado
from ecocity.nucleo.eventos import anunciados
from ecocity.nucleo.mapa import Casa, distancia
from ecocity.nucleo.regras import Regras
from ecocity.nucleo.simulacao import receita

RIO = "rio"
RECURSOS = ("energia", "agua", "alojamento", "emprego")
# Edifícios que se querem perto de uma habitação, e o nome da distância em jogo.toml.
SERVICOS = {
    "parque": "verde",
    "clinica": "clinica",
    "escola": "escola",
    "comercio": "comercio",
    "paragem": "paragem",
}

# Tudo o que a percepção sabe dizer, com o número de argumentos.
PREDICADOS = {
    "ArFraco": 1, "Perto": 2, "Poluente": 1, "Falta": 2, "Vive": 2, "Precisa": 2,
    "Descontente": 1, "TrajectoLongo": 1, "Defice": 2, "Grave": 2, "Suficiente": 2,
    "Produz": 2, "Emite": 1, "PoluicaoAlta": 1, "PoluicaoBaixa": 1, "RioDesce": 1,
    "RioEstavel": 1, "RioDegradado": 1, "Caro": 2, "PodePagar": 2, "PerdeDinheiro": 1,
    "GanhaDinheiro": 1, "DinheiroAcaba": 1, "Vizinha": 2, "Vem": 1, "SemFolga": 2,
}  # fmt: skip

Factos = dict[Atomo, str]  # cada facto com a medida que o justifica, ou "" se não há


def cidade(jogador: int) -> str:
    """O nome de uma cidade nos factos: ``d1`` ou ``d2``."""
    return f"d{jogador + 1}"


def nomes_fixos(regras: Regras) -> set[str]:
    """Os nomes que uma regra pode usar. As casas do mapa só entram por variáveis."""
    return {*regras.edificios, *regras.perfis, *regras.eventos, *RECURSOS, RIO}


def _numero(valor: float) -> str:
    return f"{round(valor, 1):g}".replace(".", ",").replace("-", "−")


def _catalogo(regras: Regras) -> Factos:
    """O que é verdade em qualquer partida: para que serve cada edifício e a quem."""
    factos: Factos = {}
    for tipo in regras.edificios.values():
        dados = (tipo.energia, tipo.agua, tipo.moradores, tipo.empregos)
        for recurso, quanto in zip(RECURSOS, dados, strict=True):
            if quanto > 0:
                factos[facto("Produz", tipo.id, recurso)] = f"+{quanto}"
        if tipo.poluicao > 0:
            factos[facto("Emite", tipo.id)] = f"emite {tipo.poluicao} por turno"
    for perfil in regras.perfis.values():
        for destino, valor in perfil.destinos.items():
            if destino in SERVICOS and valor >= regras["logica"]["interesse"]:
                factos[facto("Precisa", perfil.id, destino)] = ""
    return factos


def _ambiente(estado: Estado, jogador: int) -> Factos:
    """O rio e o que as duas cidades lhe fazem."""
    regras, factos = estado.regras, {}
    for dono in (jogador, 1 - jogador):
        total = sum(regras.edificios[tipo].poluicao for _, tipo in estado.do_jogador(dono))
        alta = total > regras["logica"]["poluicao_alta"]
        medida = f"emite {_numero(total)} por turno" if total >= 0 else f"limpa {-total} por turno"
        factos[facto("PoluicaoAlta" if alta else "PoluicaoBaixa", cidade(dono))] = medida
    variacao = rio_seguinte(estado) - estado.rio
    factos[facto("RioDesce" if variacao < 0 else "RioEstavel", RIO)] = (
        f"{'+' if variacao > 0 else ''}{_numero(variacao)} por turno"
    )
    limiar = regras["rio"]["limiar_agua"]
    if estado.rio < limiar:
        factos[facto("RioDegradado", RIO)] = f"saúde {_numero(estado.rio)}, abaixo de {limiar}"
    factos[facto("Vizinha", cidade(1 - jogador), cidade(jogador))] = ""
    return factos


def _recursos(estado: Estado, jogador: int, bairro: Bairros) -> Factos:
    """Oferta e procura de energia, água, alojamento e emprego."""
    contas, d, factos = bairro.contas, cidade(jogador), {}
    for recurso, oferta, procura, medida in (
        ("energia", contas.energia_oferta, contas.energia_procura, "produz {}, gasta {}"),
        ("agua", contas.agua_oferta, contas.agua_procura, "produz {}, gasta {}"),
        ("alojamento", contas.lugares, contas.procura_habitacao, "{} lugares para {}"),
        ("emprego", contas.empregos, bairro.procuram_emprego, "{} empregos para {}"),
    ):
        medida = medida.format(_numero(oferta), procura)
        if oferta >= procura:
            factos[facto("Suficiente", recurso, d)] = medida
            continue
        factos[facto("Defice", recurso, d)] = medida
        if oferta < procura * estado.regras["logica"]["defice_grave"]:
            factos[facto("Grave", recurso, d)] = medida
    return factos


def _eventos(estado: Estado, jogador: int, bairro: Bairros) -> Factos:
    """O que já foi anunciado, e que recurso deixa de chegar quando começar."""
    contas, d, factos = bairro.contas, cidade(jogador), {}
    for evento in anunciados(estado):
        tipo = estado.regras.eventos[evento.tipo]
        factos[facto("Vem", tipo.id)] = f"do turno {evento.inicio} ao {evento.fim}"
        for recurso, corte, oferta, procura in (
            ("energia", tipo.energia, contas.energia_oferta, contas.energia_procura),
            ("agua", tipo.agua, contas.agua_oferta, contas.agua_procura),
        ):
            # Se já falta hoje, há outras regras que o dizem.
            if corte * oferta < procura <= oferta:
                medida = f"vai produzir {_numero(corte * oferta)}, gasta {procura}"
                factos[facto("SemFolga", recurso, d)] = medida
    return factos


def _dinheiro(estado: Estado, jogador: int) -> Factos:
    saldo, d, factos = estado.cidades[jogador].saldo, cidade(jogador), {}
    for tipo in estado.regras.edificios.values():
        # Sem contar a estrada, que depende da casa.
        nome = "Caro" if tipo.custo > saldo else "PodePagar"
        factos[facto(nome, tipo.id, d)] = f"custa {tipo.custo}, há {_numero(saldo)}"
    por_turno = receita(estado, jogador)
    if por_turno:
        nome = "PerdeDinheiro" if por_turno < 0 else "GanhaDinheiro"
        sinal = "+" if por_turno > 0 else ""
        factos[facto(nome, d)] = f"{sinal}{_numero(por_turno)} por turno"
    if saldo + por_turno * estado.regras["logica"]["turnos_de_reserva"] < 0:
        factos[facto("DinheiroAcaba", d)] = f"saldo {_numero(saldo)}"
    return factos


def _poluentes(estado: Estado) -> list[Casa]:
    """Das duas cidades, porque a poluição não pára na margem."""
    tipos = estado.regras.edificios
    casas = [c for c, e in estado.edificios.items() if tipos[e.tipo].poluicao > 0]
    return sorted(casas, key=estado.regras.mapa.ordem)


def _habitacoes(estado: Estado, bairro: Bairros) -> Factos:
    """O que se passa em cada habitação e quem lá vive."""
    regras, factos = estado.regras, {}
    limiares, cidadaos = regras["logica"], regras["cidadaos"]
    poluentes = _poluentes(estado)
    for f in poluentes:
        emite = regras.edificios[estado.edificios[f].tipo].poluicao
        factos[facto("Poluente", f)] = f"emite {emite} por turno"

    for h in bairro.lugares:
        if (ar := qualidade_ar(estado, h)) < limiares["ar_fraco"]:
            factos[facto("ArFraco", h)] = f"nota {ar:.0f} em 100"
        # O mais próximo primeiro: é o que aparece na explicação.
        for f in sorted(poluentes, key=lambda f: distancia(h, f)):
            if (passos := distancia(h, f)) < regras["ar"]["alcance"]:
                factos[facto("Perto", h, f)] = f"a {passos} casa{'s' if passos > 1 else ''}"
        for servico, limite in SERVICOS.items():
            if not bairro.ha_perto(h, servico, limite):
                maximo = regras["distancias"][limite]
                factos[facto("Falta", servico, h)] = f"até {maximo} casas"

        dentro = [i for i, m in enumerate(bairro.moradores) if m.habitacao == h]
        for i in dentro:
            factos[facto("Vive", bairro.moradores[i].perfil, h)] = ""
        mal = sum(bairro.moradores[i].satisfacao < cidadaos["limiar"] for i in dentro)
        if mal:
            limiar = _numero(100 * cidadaos["limiar"])
            factos[facto("Descontente", h)] = f"{mal} de {len(dentro)} abaixo de {limiar}"
        destinos = [bairro.decisoes[i].escolhida.destino for i in dentro]
        custo = max((d.custo for d in destinos if d), default=0)
        if custo >= limiares["trajecto_longo"]:
            factos[facto("TrajectoLongo", h)] = f"custo {_numero(custo)}"
    return factos


def perceber(estado: Estado, jogador: int) -> Factos:
    """Tudo o que é verdade para a cidade deste jogador, com a medida de cada facto."""
    bairro = bairros(estado, jogador)
    return {
        **_catalogo(estado.regras),
        **_ambiente(estado, jogador),
        **_recursos(estado, jogador, bairro),
        **_eventos(estado, jogador, bairro),
        **_dinheiro(estado, jogador),
        **_habitacoes(estado, bairro),
    }
