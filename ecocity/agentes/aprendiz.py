"""O presidente que aprendeu sozinho: a tabela diz a área, a lógica diz o edifício e onde."""

import json
import random
from pathlib import Path
from time import perf_counter

from ecocity.agentes.candidatas import tipos_a_pagar
from ecocity.agentes.registo import Agente, Prioridade, RegistoDecisao
from ecocity.agentes.sitios import Sitios
from ecocity.aprendizagem.qlearning import Tabela
from ecocity.aprendizagem.situacao import QUANTAS, RESPOSTAS, resumir
from ecocity.configuracao import RAIZ
from ecocity.logica.conhecimento import Base
from ecocity.logica.conselheiro import Parecer, aconselhar
from ecocity.nucleo.accoes import Accao, Construir, Melhorar, Poupar
from ecocity.nucleo.estado import Estado

# As acções do Q-learning. Mudá-las obriga a treinar outra vez.
PRIORIDADES = {
    "habitacao": ("habitacao",),
    "emprego": ("comercio", "industria"),
    "energia": ("parque_solar", "central_gasoleo"),
    "agua": ("eta",),
    "mobilidade": ("paragem",),
    "verde": ("parque", "reciclagem"),
    "servicos": ("escola", "clinica"),
}
AREAS = tuple(PRIORIDADES)

FICHEIRO = RAIZ / "modelos" / "q.json"
VERSAO = 1  # muda quando o formato do ficheiro muda


def descrever_tabela(limites: dict) -> dict:
    """O que as linhas e as colunas querem dizer. Se mudar, as notas guardadas já não servem."""
    return {
        "versao": VERSAO,
        "areas": {area: list(tipos) for area, tipos in PRIORIDADES.items()},
        "respostas": {pergunta: list(textos) for pergunta, textos in RESPOSTAS.items()},
        "limites": {nome: limites[nome] for nome in ("dinheiro", "poluicao")},
    }


def carregar_tabela(limites: dict, ficheiro: Path = FICHEIRO) -> Tabela | None:
    """``None`` se o ficheiro faltar, estiver estragado ou for de outra versão."""
    tabela = Tabela(len(AREAS))
    try:
        dados = json.loads(ficheiro.read_text(encoding="utf-8"))
        if any(dados[campo] != valor for campo, valor in descrever_tabela(limites).items()):
            return None
        for numero, linha in dados["tabela"].items():
            notas, visitas = [*map(float, linha["notas"])], [*map(int, linha["visitas"])]
            if not 0 <= int(numero) < QUANTAS or {len(notas), len(visitas)} != {len(AREAS)}:
                return None
            tabela.repor(int(numero), notas, visitas)
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None
    return tabela


def areas_em_falta(parecer: Parecer) -> list[int]:
    """As áreas em que a lógica pede algum edifício. Se não pedir nada, todas."""
    pedidos = {c.tipo for c in parecer.a_seguir}
    faltam = [i for i, tipos in enumerate(PRIORIDADES.values()) if pedidos & set(tipos)]
    return faltam or list(range(len(AREAS)))


def cumprir(estado: Estado, area: str, parecer: Parecer) -> Accao:
    """Um edifício desta área na melhor casa, ou uma melhoria. Sem dinheiro ou sítio, poupa."""
    sitios = Sitios(estado)
    pedidos, outros = tipos_a_pagar(estado, parecer)

    def construir(tipos: list[str]) -> Accao | None:
        for tipo in (t for t in tipos if t in PRIORIDADES[area]):
            for casa in sitios.melhores(tipo):
                if not sitios.tranca(casa):
                    return Construir(tipo, casa)
        return None

    def melhorar() -> Accao | None:
        for conselho in parecer.a_melhorar:
            if conselho.tipo in PRIORIDADES[area] and (casas := sitios.por_melhorar(conselho.tipo)):
                return Melhorar(casas[0])
        return None

    return construir(pedidos) or melhorar() or construir(outros) or Poupar()


class Aprendiz(Agente):
    """Joga pela tabela, sem a mudar. Com a tabela vazia, sorteia a prioridade."""

    def __init__(self, base: Base, tabela: Tabela | None, semente: int | str):
        self.base, self.tabela = base, tabela or Tabela(len(AREAS))
        self._acaso = random.Random(semente)

    def decidir(self, estado: Estado) -> RegistoDecisao:
        comeco = perf_counter()
        situacao = resumir(estado, estado.jogador)
        parecer = aconselhar(estado, estado.jogador, self.base)
        possiveis = areas_em_falta(parecer)
        area = AREAS[self.tabela.escolher(situacao.numero, self._acaso, possiveis=possiveis)]
        prioridade = Prioridade(
            area,
            situacao,
            dict(zip(AREAS, self.tabela.notas(situacao.numero), strict=True)),
            dict(zip(AREAS, self.tabela.visitas(situacao.numero), strict=True)),
            tuple(AREAS[i] for i in possiveis),
        )
        accao = cumprir(estado, area, parecer)
        tempo = 1000 * (perf_counter() - comeco)
        return RegistoDecisao(
            "qlearning", estado, accao, parecer, prioridade=prioridade, tempo_ms=tempo
        )
