"""O cidadão: percebe o seu bairro, dá uma utilidade a cada opção e escolhe a melhor."""

from collections.abc import Iterator
from functools import cached_property
from typing import NamedTuple

from ecocity.nucleo.ambiente import qualidade_ar
from ecocity.nucleo.balanco import balanco
from ecocity.nucleo.estado import Cidadao, Estado
from ecocity.nucleo.mapa import Casa, distancia
from ecocity.nucleo.regras import DESEJOS, EMPREGO, Perfil
from ecocity.nucleo.trajectos import Trajecto, rede_de

SERVICOS = ("escola", "clinica", "comercio")

Vagas = dict[Casa, int]  # empregos ainda livres em cada edifício


class Destino(NamedTuple):
    """Um sítio aonde o cidadão pode ir."""

    actividade: str  # EMPREGO ou o tipo do edifício
    casa: Casa
    caminho: tuple[Casa, ...]
    custo: float
    proximidade: float  # 1 à porta de casa, 0 longe demais


class Percepcao(NamedTuple):
    """Tudo o que o cidadão sabe quando decide. As notas vão de 0 a 1."""

    ar_verde: float
    servicos: float
    agua_luz: float
    destinos: tuple[Destino, ...]


class Opcao(NamedTuple):
    """``destino`` é ``None`` se ficar em casa."""

    destino: Destino | None
    notas: dict[str, float]  # uma por desejo
    utilidade: float

    @property
    def trabalha(self) -> bool:
        return self.destino is not None and self.destino.actividade == EMPREGO


class Decisao(NamedTuple):
    percepcao: Percepcao
    opcoes: tuple[Opcao, ...]
    escolhida: Opcao


def _avaliar(perfil: Perfil, percepcao: Percepcao, destino: Destino | None) -> Opcao:
    notas = {
        "trajecto": destino.proximidade * perfil.destinos[destino.actividade] if destino else 0.0,
        "emprego": float(destino is not None and destino.actividade == EMPREGO),
        "ar_verde": percepcao.ar_verde,
        "servicos": percepcao.servicos,
        "agua_luz": percepcao.agua_luz,
    }
    return Opcao(destino, notas, sum([perfil.pesos[d] * notas[d] for d in DESEJOS]))


def decidir(perfil: Perfil, percepcao: Percepcao) -> Decisao:
    """A função do agente: só usa a percepção. Em caso de empate, fica a primeira opção."""
    opcoes = tuple(_avaliar(perfil, percepcao, d) for d in (None, *percepcao.destinos))
    return Decisao(percepcao, opcoes, max(opcoes, key=lambda o: o.utilidade))


class Bairros:
    """O que se percebe em cada habitação de uma cidade. É o que liga o agente ao estado."""

    def __init__(self, estado: Estado, jogador: int):
        self.estado, self.jogador = estado, jogador
        self.moradores = estado.cidades[jogador].moradores
        self.contas = balanco(estado, jogador)
        self.rede = rede_de(estado, jogador)
        self.dados = dados = estado.catalogo_de(jogador)
        # A ordem do mapa desempata por igual dos dois lados do rio.
        self.edificios = sorted(
            estado.do_jogador(jogador), key=lambda par: estado.regras.mapa.ordem(par[0])
        )
        self.lugares = {c: dados[c].moradores for c, _ in self.edificios if dados[c].moradores}
        self._empregos = {c: dados[c].empregos for c, _ in self.edificios if dados[c].empregos}
        self.agua_luz = (self.contas.cobertura_agua + self.contas.cobertura_energia) / 2
        self._locais: dict[Casa, tuple[float, float]] = {}
        self._trajectos: dict[Casa, list[tuple[Casa, str, Trajecto]]] = {}
        self._alcance: dict[tuple[str, Casa], tuple[Destino, ...]] = {}

    def ha_perto(self, habitacao: Casa, tipo: str, limite: str) -> bool:
        maximo = self.estado.regras["distancias"][limite]
        return any(
            t == tipo and distancia(habitacao, c) <= maximo + self.dados[c].alcance
            for c, t in self.edificios
        )

    def _local(self, habitacao: Casa) -> tuple[float, float]:
        if habitacao not in self._locais:
            peso_ar = self.estado.regras["indicadores"]["peso_ar"]
            ar = qualidade_ar(self.estado, habitacao) / 100
            parque = self.ha_perto(habitacao, "parque", "verde")
            servicos = sum(self.ha_perto(habitacao, s, s) for s in SERVICOS) / len(SERVICOS)
            self._locais[habitacao] = peso_ar * ar + (1 - peso_ar) * parque, servicos
        return self._locais[habitacao]

    def ar_verde(self, habitacao: Casa) -> float:
        return self._local(habitacao)[0]

    def _trajectos_de(self, habitacao: Casa) -> list[tuple[Casa, str, Trajecto]]:
        """Os edifícios a que se chega daqui. Procuram-se uma vez para todos os perfis."""
        if habitacao not in self._trajectos:
            visitados = {t for p in self.estado.regras.perfis.values() for t in p.destinos}
            uteis = (
                (casa, tipo)
                for casa, tipo in self.edificios
                if casa != habitacao and (tipo in visitados or casa in self._empregos)
            )
            todos = ((c, t, self.rede.trajecto(habitacao, c)) for c, t in uteis)
            self._trajectos[habitacao] = [par for par in todos if par[2]]
        return self._trajectos[habitacao]

    def _todos_os_destinos(self, perfil: Perfil, habitacao: Casa) -> Iterator[Destino]:
        """Aonde se chega a partir desta habitação, como se houvesse vagas para todos."""
        maximo = self.estado.regras["trajectos"]["maximo"]
        for casa, tipo, trajecto in self._trajectos_de(habitacao):
            actividades = [tipo] if tipo in perfil.destinos else []
            if perfil.procura_emprego and casa in self._empregos:
                actividades.append(EMPREGO)
            proximidade = max(0.0, 1 - trajecto.custo / maximo)
            for a in actividades:
                yield Destino(a, casa, trajecto.caminho, trajecto.custo, proximidade)

    def _destinos(self, perfil: Perfil, habitacao: Casa, vagas: Vagas) -> tuple[Destino, ...]:
        chave = perfil.id, habitacao
        if chave not in self._alcance:
            self._alcance[chave] = tuple(self._todos_os_destinos(perfil, habitacao))
        return tuple(
            d for d in self._alcance[chave] if d.actividade != EMPREGO or vagas.get(d.casa, 0) > 0
        )

    def perceber(self, perfil: Perfil, habitacao: Casa, vagas: Vagas) -> Percepcao:
        """Os sensores de quem vive nesta habitação."""
        ar_verde, servicos = self._local(habitacao)
        return Percepcao(
            ar_verde=ar_verde,
            servicos=servicos,
            agua_luz=self.agua_luz,
            destinos=self._destinos(perfil, habitacao, vagas),
        )

    def decidir(self, cidadao: Cidadao, habitacao: Casa, vagas: Vagas) -> Decisao:
        """O que o cidadão faria se vivesse nesta habitação."""
        perfil = self.estado.regras.perfis[cidadao.perfil]
        return decidir(perfil, self.perceber(perfil, habitacao, vagas))

    @cached_property
    def _dia(self) -> tuple[tuple[Decisao, ...], Vagas]:
        """Quem chegou primeiro escolhe primeiro; os outros vêem as vagas que sobram."""
        dias, regras = self.estado.dias, self.estado.regras
        depende_de = self._tudo_o_que_conta()
        if self.jogador in dias:
            antes, mesmas_regras, dia = dias[self.jogador]
            if mesmas_regras is regras and antes == depende_de:
                return dia
        dia = self._decidir_todos()
        dias[self.jogador] = depende_de, regras, dia
        return dia

    def _tudo_o_que_conta(self) -> tuple:
        """Se isto não mudou, os cidadãos decidem o mesmo. A satisfação não entra."""
        estado = self.estado
        emissoes = ((casa, estado.dados(casa).poluicao) for casa in estado.edificios)
        return (
            self.agua_luz,
            [(c.perfil, c.habitacao) for c in self.moradores],
            self.edificios,
            [c for c, _ in self.edificios if estado.edificios[c].melhorado],
            [(casa, quanto) for casa, quanto in emissoes if quanto],  # o ar vem das duas cidades
            None if estado.regras.estimar_trajectos else estado.estradas,
        )

    def _decidir_todos(self) -> tuple[tuple[Decisao, ...], Vagas]:
        vagas, escolhas = dict(self._empregos), []
        for cidadao in self.moradores:
            decisao = self.decidir(cidadao, cidadao.habitacao, vagas)
            ocupar(vagas, decisao)
            escolhas.append(decisao)
        return tuple(escolhas), vagas

    @property
    def decisoes(self) -> tuple[Decisao, ...]:
        """Uma por morador, pela mesma ordem."""
        return self._dia[0]

    @property
    def vagas(self) -> Vagas:
        """Cópia dos empregos que ninguém ocupou."""
        return dict(self._dia[1])

    @property
    def empregados(self) -> int:
        return sum(d.escolhida.trabalha for d in self.decisoes)

    @property
    def procuram_emprego(self) -> int:
        perfis = self.estado.regras.perfis
        return sum(perfis[c.perfil].procura_emprego for c in self.moradores)


def ocupar(vagas: Vagas, decisao: Decisao, quantas: int = 1) -> None:
    """Retira a vaga de quem vai trabalhar, ou devolve-a com ``quantas=-1``."""
    if decisao.escolhida.trabalha:
        vagas[decisao.escolhida.destino.casa] -= quantas


def bairros(estado: Estado, jogador: int) -> Bairros:
    """As contas fazem-se uma vez por estado, porque um estado nunca muda."""
    if jogador not in estado.memo:
        estado.memo[jogador] = Bairros(estado, jogador)
    return estado.memo[jogador]
