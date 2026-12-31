"""Regras do jogo, de ``config/jogo.toml``, com os parâmetros de IA de ``config/ia.toml``."""

from dataclasses import dataclass, replace
from functools import cached_property
from math import inf, isclose

from ecocity.configuracao import ErroConfiguracao, carregar
from ecocity.nucleo.eventos import TipoEvento
from ecocity.nucleo.mapa import Mapa
from ecocity.pesquisa.caminhos import PRIORIDADES


@dataclass(frozen=True)
class TipoEdificio:
    """Uma linha do catálogo. Energia e água: positivo produz, negativo consome."""

    id: str
    nome: str
    custo: int
    manutencao: int
    energia: int
    agua: int
    moradores: int
    empregos: int
    poluicao: int
    rendimento: int = 0  # moedas por turno, além dos impostos
    alcance: int = 0  # casas a mais até onde serve; só uma melhoria o dá

    @property
    def renovavel(self) -> bool:
        """Produz energia sem poluir."""
        return self.energia > 0 and self.poluicao <= 0


@dataclass(frozen=True)
class Melhoria:
    """O que um edifício passa a ser depois de melhorado."""

    nome: str
    texto: str  # o que ganha, numa frase
    custo: int
    dados: TipoEdificio  # os números novos, completos


# O que um cidadão valoriza. A ordem é a que se vê na ficha.
DESEJOS = ("trajecto", "emprego", "ar_verde", "servicos", "agua_luz")
EMPREGO = "emprego"  # destino que serve qualquer edifício com vagas


@dataclass(frozen=True)
class Perfil:
    """Um tipo de cidadão: o que valoriza e onde lhe interessa ir."""

    id: str
    nome: str
    pesos: dict[str, float]
    destinos: dict[str, float]

    @property
    def procura_emprego(self) -> bool:
        return EMPREGO in self.destinos


@dataclass(frozen=True)
class Regras:
    """Todos os números do jogo. Cada secção do ficheiro é um dicionário."""

    dados: dict
    estimar_trajectos: bool = False  # só durante o Minimax, para ser rápido

    @cached_property
    def estimadas(self) -> "Regras":
        """As mesmas regras, com os trajectos dos cidadãos estimados em vez de procurados."""
        return replace(self, estimar_trajectos=True)

    @cached_property
    def mapa(self) -> Mapa:
        return Mapa(**self.dados["mapa"])

    @cached_property
    def edificios(self) -> dict[str, TipoEdificio]:
        return {i: TipoEdificio(id=i, **d) for i, d in self.dados["edificios"].items()}

    @cached_property
    def melhorias(self) -> dict[str, Melhoria]:
        """Cada linha de ``[melhorias]`` diz só os números que mudam."""
        return {
            i: Melhoria(
                d["nome"], d["texto"], d["custo"], replace(self.edificios[i], **d.get("muda", {}))
            )
            for i, d in self.dados["melhorias"].items()
        }

    def dados_de(self, tipo: str, melhorado: bool = False) -> TipoEdificio:
        return self.melhorias[tipo].dados if melhorado else self.edificios[tipo]

    @cached_property
    def perfis(self) -> dict[str, Perfil]:
        return {i: Perfil(id=i, **d) for i, d in self.dados["perfis"].items()}

    @cached_property
    def eventos(self) -> dict[str, TipoEvento]:
        return {i: TipoEvento(id=i, **d) for i, d in self.dados["eventos"].items()}

    def com(self, mudancas: dict[str, dict]) -> "Regras":
        """Regras novas, com alguns números trocados. As outras ficam como estavam."""
        trocadas = {s: self.dados[s] | valores for s, valores in mudancas.items()}
        return Regras(self.dados | trocadas, self.estimar_trajectos)

    def do_tamanho(self, id_: str) -> "Regras":
        """As regras para uma cidade de outro tamanho, no jogo livre."""
        return self.com(self.dados["tamanhos"][id_].get("muda", {}))

    @property
    def turnos(self) -> int:
        return self.dados["partida"]["turnos"]

    def __getitem__(self, seccao: str) -> dict:
        return self.dados[seccao]


def _validar_pesquisa(pesquisa: dict) -> None:
    """Um engano em ``ia.toml`` tem de se perceber logo, porque se altera ao vivo."""
    algoritmo, peso = pesquisa.get("algoritmo"), pesquisa.get("peso_heuristica")
    if algoritmo not in PRIORIDADES:
        opcoes = ", ".join(PRIORIDADES)
        raise ErroConfiguracao(f"ia.toml: algoritmo {algoritmo!r} não existe. Usa: {opcoes}")
    if not isinstance(peso, int | float) or not 0 <= peso < inf:
        raise ErroConfiguracao(f"ia.toml: peso_heuristica tem de ser 0 ou mais, não {peso!r}")


INTERRUPTORES = ("mrv", "forward_checking", "ac3")
LIMITES = {"max_nos": 1, "max_edificios": 1, "distancia_poluentes": 0, "distancia_rio": 0}


def _validar_csp(csp: dict, regras: Regras) -> None:
    for nome in INTERRUPTORES:
        if not isinstance(csp.get(nome), bool):
            raise ErroConfiguracao(f"ia.toml: {nome} tem de ser true ou false")
    for nome, minimo in LIMITES.items():
        valor = csp.get(nome)
        if type(valor) is not int or valor < minimo:
            raise ErroConfiguracao(f"ia.toml: {nome} tem de ser um inteiro, {minimo} ou mais")
    for nome, existentes in (
        ("longe_de_poluentes", regras.edificios),
        ("perto_de_habitacao", regras["distancias"]),
    ):
        if not isinstance(csp.get(nome), list):
            raise ErroConfiguracao(f"ia.toml: {nome} tem de ser uma lista")
        if estranhos := set(csp[nome]) - set(existentes):
            opcoes = ", ".join(existentes)
            raise ErroConfiguracao(f"ia.toml: {nome} só aceita {opcoes}, não {estranhos.pop()!r}")


# Limites da percepção do Willfredy: o menor e o maior valor que fazem sentido.
LIMIARES = {
    "ar_fraco": (0, 100),
    "poluicao_alta": (0, inf),
    "defice_grave": (0, 1),
    "trajecto_longo": (0, inf),
    "turnos_de_reserva": (0, inf),
    "pouco_dinheiro": (0, inf),
    "interesse": (0, 1),
}


def _validar_logica(logica: dict) -> None:
    for nome, (minimo, maximo) in LIMIARES.items():
        valor = logica.get(nome)
        if type(valor) not in (int, float) or not minimo <= valor <= maximo:
            ate = "ou mais" if maximo == inf else f"a {maximo}"
            raise ErroConfiguracao(f"ia.toml: {nome} tem de ser um número, {minimo} {ate}")


INTEIROS_DO_MINIMAX = (
    "profundidade", "max_candidatas", "max_nos_minimax", "prazo_ms", "casas_por_tipo",
    "max_melhorias", "turnos_do_dinheiro", "nos_a_antecipar", "ideias",
)  # fmt: skip


def _validar_minimax(minimax: dict) -> None:
    if not isinstance(minimax.get("cortes_alfa_beta"), bool):
        raise ErroConfiguracao("ia.toml: cortes_alfa_beta tem de ser true ou false")
    for nome in INTEIROS_DO_MINIMAX:
        valor = minimax.get(nome)
        if type(valor) is not int or valor < 1:
            raise ErroConfiguracao(f"ia.toml: {nome} tem de ser um inteiro, 1 ou mais")
    if minimax["max_nos_minimax"] < minimax["max_candidatas"]:
        raise ErroConfiguracao("ia.toml: max_nos_minimax tem de chegar para todas as candidatas")
    for nome in ("peso_rio", "multa_saldo", "saida_minima", "peso_dinheiro", "reserva"):
        valor = minimax.get(nome)
        if type(valor) not in (int, float) or not 0 <= valor < inf:
            raise ErroConfiguracao(f"ia.toml: {nome} tem de ser um número, 0 ou mais")


def _validar_equipa(equipa: dict) -> None:
    for nome in ("peso_rio", "multa_saldo"):
        if not _numero(equipa.get(nome), 0, inf):
            raise ErroConfiguracao(f"ia.toml: {nome} de [equipa] tem de ser um número, 0 ou mais")


# O que torna um sítio bom para um edifício. Ver ecocity/agentes/candidatas.py.
SITIOS = ("perto", "servir", "repetir", "ar", "limpar", "margem", "rua")


def _validar_sitios(sitios: dict) -> None:
    for nome in SITIOS:
        valor = sitios.get(nome)
        if type(valor) not in (int, float) or not 0 <= valor < inf:
            raise ErroConfiguracao(f"ia.toml: {nome} tem de ser um número, 0 ou mais")


def _validar_estilos(regras: Regras) -> None:
    confianca, registos = (regras["estilo"].get(c) for c in ("confianca", "registos"))
    if type(confianca) not in (int, float) or not 0 <= confianca <= 1:
        raise ErroConfiguracao("ia.toml: confianca tem de ser um número, 0 a 1")
    if not isinstance(registos, list) or not all(type(t) is int and t > 0 for t in registos):
        raise ErroConfiguracao("ia.toml: registos tem de ser uma lista de turnos")
    for id_, estilo in regras["estilos"].items():
        onde = f"ia.toml, estilo {id_}"
        if {type(estilo.get(c)) for c in ("nome", "carta")} != {str}:
            raise ErroConfiguracao(f"{onde}: faltam o nome ou a carta")
        for campo, existentes in (("favoritos", regras.edificios), ("descura", INDICADORES)):
            if not isinstance(estilo.get(campo), list):
                raise ErroConfiguracao(f"{onde}: {campo} tem de ser uma lista")
            if estranhos := set(estilo[campo]) - set(existentes):
                raise ErroConfiguracao(f"{onde}: {campo} não aceita {min(estranhos)!r}")


def _numero(valor: object, minimo: float, maximo: float) -> bool:
    return type(valor) in (int, float) and minimo <= valor <= maximo


def validar_desafio(regras: Regras) -> None:
    desafio = regras["desafio"]
    for nome, maximo in (("inicio", 1), ("passo", 1), ("margem", 100)):
        if not _numero(desafio.get(nome), 0, maximo):
            raise ErroConfiguracao(f"ia.toml: {nome} tem de ser um número, 0 a {maximo}")
    curva = desafio.get("curva")
    if not isinstance(curva, list) or not curva or not all(_numero(v, 0, 100) for v in curva):
        raise ErroConfiguracao("ia.toml: curva tem de ser uma lista de notas, 0 a 100")
    forcas = list(regras["forcas"].items())
    if not forcas:
        raise ErroConfiguracao("ia.toml: falta pelo menos uma força em [forcas]")
    anterior = 0.0
    for i, (id_, forca) in enumerate(forcas):
        onde = f"ia.toml, força {id_}"
        campos = {"nome", "profundidade", "folga"} | ({"sobe", "desce"} if i else set())
        if set(forca) != campos:
            raise ErroConfiguracao(f"{onde}: os campos são {', '.join(sorted(campos))}")
        if type(forca["profundidade"]) is not int or forca["profundidade"] < 1:
            raise ErroConfiguracao(f"{onde}: profundidade tem de ser um inteiro, 1 ou mais")
        if not _numero(forca["folga"], 0, 100):
            raise ErroConfiguracao(f"{onde}: folga tem de ser um número, 0 a 100")
        if i == 0:
            continue
        # Entre os dois limites a força não muda. Sem esse intervalo, não havia histerese.
        if not all(_numero(forca[c], 0, 1) for c in ("sobe", "desce")):
            raise ErroConfiguracao(f"{onde}: sobe e desce vão de 0 a 1")
        if not anterior < forca["sobe"] or not forca["desce"] < forca["sobe"]:
            raise ErroConfiguracao(f"{onde}: sobe tem de ser maior que desce e que o anterior")
        anterior = forca["sobe"]


def _validar_missoes(regras: Regras) -> None:
    missoes = regras["missoes"]
    for nome in ("primeira", "turnos"):
        if type(missoes.get(nome)) is not int or missoes[nome] < 1:
            raise ErroConfiguracao(f"ia.toml: {nome} tem de ser um inteiro, 1 ou mais")
    if not _numero(missoes.get("teto"), 1, 100):
        raise ErroConfiguracao("ia.toml: teto tem de ser um número, 1 a 100")
    subida = missoes.get("subida")
    certa = isinstance(subida, list) and len(subida) == 2
    if not certa or not all(_numero(s, 1, 100) for s in subida) or subida[0] > subida[1]:
        raise ErroConfiguracao("ia.toml: subida tem de ser [menor, maior], de 1 a 100")


def _validar_qlearning(qlearning: dict) -> None:
    for nome, minimo, maximo in (("alfa", 0, 1), ("gama", 0, 1), ("castigo", 0, inf)):
        if not _numero(qlearning.get(nome), minimo, maximo):
            ate = "ou mais" if maximo == inf else f"a {maximo}"
            raise ErroConfiguracao(f"ia.toml: {nome} tem de ser um número, {minimo} {ate}")
    for nome in ("partidas", "ronda"):
        if type(qlearning.get(nome)) is not int or qlearning[nome] < 1:
            raise ErroConfiguracao(f"ia.toml: {nome} tem de ser um inteiro, 1 ou mais")
    epsilon = qlearning.get("epsilon")
    certo = isinstance(epsilon, list) and len(epsilon) == 2
    if not certo or not all(_numero(e, 0, 1) for e in epsilon) or epsilon[0] < epsilon[1]:
        raise ErroConfiguracao("ia.toml: epsilon tem de ser [começo, fim], de 0 a 1, a descer")
    # Dois limites separam três respostas.
    for nome in ("dinheiro", "poluicao"):
        limites = qlearning.get(nome)
        certo = isinstance(limites, list) and len(limites) == 2
        if not certo or not all(_numero(v, -inf, inf) for v in limites) or limites[0] >= limites[1]:
            raise ErroConfiguracao(f"ia.toml: {nome} tem de ser [menor, maior]")


def _validar_eventos(regras: Regras) -> None:
    for evento in regras.eventos.values():
        onde = f"jogo.toml, evento {evento.id}"
        if type(evento.turnos) is not int or evento.turnos < 1:
            raise ErroConfiguracao(f"{onde}: turnos tem de ser um inteiro, 1 ou mais")
        for nome in ("agua", "energia", "solar"):
            if not _numero(getattr(evento, nome), 0, inf):
                raise ErroConfiguracao(f"{onde}: {nome} tem de ser um número, 0 ou mais")
        if not _numero(evento.rio, -100, 100):
            raise ErroConfiguracao(f"{onde}: rio vai de -100 a 100")
        if estranhos := set(evento.moedas) - set(regras.edificios):
            raise ErroConfiguracao(f"{onde}: não existe o edifício {min(estranhos)!r}")
    if type(regras["avisos"]["turnos"]) is not int or regras["avisos"]["turnos"] < 0:
        raise ErroConfiguracao("jogo.toml: turnos de [avisos] tem de ser um inteiro, 0 ou mais")


def _validar_melhorias(regras: Regras) -> None:
    """Uma melhoria com o nome de um campo trocado não mudava nada, e ninguém dava por isso."""
    for id_, melhoria in regras["melhorias"].items():
        onde = f"jogo.toml, melhoria {id_}"
        if id_ not in regras.edificios:
            raise ErroConfiguracao(f"{onde}: não existe esse edifício")
        if type(melhoria.get("custo")) is not int or melhoria["custo"] < 1:
            raise ErroConfiguracao(f"{onde}: custo tem de ser um inteiro, 1 ou mais")
        estranhos = set(melhoria.get("muda", {})) - set(TipoEdificio.__dataclass_fields__)
        if estranhos:
            raise ErroConfiguracao(f"{onde}: não existe o campo {min(estranhos)!r}")


def _validar_cidadaos(regras: Regras) -> None:
    """Os pesos somam 1, para a utilidade ficar entre 0 e 1. Os nomes têm de existir."""
    for perfil in regras.perfis.values():
        onde = f"jogo.toml, perfil {perfil.id}"
        if set(perfil.pesos) != set(DESEJOS) or min(perfil.pesos.values()) < 0:
            raise ErroConfiguracao(f"{onde}: os pesos são {', '.join(DESEJOS)}, de 0 a 1")
        if not isclose(sum(perfil.pesos.values()), 1):
            raise ErroConfiguracao(f"{onde}: os pesos têm de somar 1")
        if estranhos := set(perfil.destinos) - {EMPREGO, *regras.edificios}:
            raise ErroConfiguracao(f"{onde}: não existe o destino {sorted(estranhos)[0]!r}")
        if not all(0 <= valor <= 1 for valor in perfil.destinos.values()):
            raise ErroConfiguracao(f"{onde}: o valor de um destino vai de 0 a 1")
    chegada = regras["cidadaos"]["chegada"]
    if not chegada or not set(chegada) <= set(regras.perfis):
        raise ErroConfiguracao("jogo.toml: a chegada de [cidadaos] só pode ter perfis que existem")


SECCOES_DE_IA = (
    "pesquisa", "csp", "logica", "minimax", "sitios", "estilo", "estilos", "desafio", "forcas",
    "missoes", "qlearning", "equipa",
)  # fmt: skip
# Os campos de ``Indicadores``, que não se podem importar daqui sem um ciclo.
INDICADORES = (
    "habitacao", "transportes", "agua", "energia", "espacos_verdes", "qualidade_vida",
)  # fmt: skip


def carregar_regras() -> Regras:
    ia = carregar("ia")
    seccoes = {s: ia.get(s, {}) for s in SECCOES_DE_IA}
    _validar_pesquisa(seccoes["pesquisa"])
    _validar_logica(seccoes["logica"])
    _validar_minimax(seccoes["minimax"])
    _validar_sitios(seccoes["sitios"])
    _validar_equipa(seccoes["equipa"])
    _validar_qlearning(seccoes["qlearning"])
    regras = Regras(carregar("jogo") | seccoes)
    try:
        _ = regras.mapa, regras.edificios
        custos = [regras["ligacao"][c] for c in ("rua", "casa_nova")]
        custos += [regras["trajectos"][c] for c in ("rua", "rua_servida", "maximo")]
        _validar_cidadaos(regras)
        _validar_melhorias(regras)
        _validar_eventos(regras)
        _validar_csp(regras["csp"], regras)
        _validar_estilos(regras)
        validar_desafio(regras)
        for tamanho in regras["tamanhos"]:
            _ = regras.do_tamanho(tamanho).mapa
        _validar_missoes(regras)
    except (KeyError, TypeError) as erro:
        raise ErroConfiguracao(f"jogo.toml está incompleto: {erro}") from erro
    if min(custos) <= 0:
        raise ErroConfiguracao(
            "jogo.toml: os custos de [ligacao] e [trajectos] têm de ser maiores que 0"
        )
    return regras
