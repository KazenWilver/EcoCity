"""Os presidentes que comparam jogadas: Utilidade e Minimax."""

import gc
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import replace
from math import inf
from random import Random
from time import perf_counter

from ecocity.agentes.candidatas import gerar, imaginar, planear
from ecocity.agentes.registo import Agente, RegistoDecisao
from ecocity.agentes.sitios import Sitios
from ecocity.aprendizagem.desafio import Forca
from ecocity.aprendizagem.historico import Historico
from ecocity.aprendizagem.modelo import EstiloPrevisto, Modelo
from ecocity.logica.conhecimento import Base
from ecocity.logica.conselheiro import aconselhar
from ecocity.nucleo.accoes import Accao, Poupar, aplicar_accao
from ecocity.nucleo.ambiente import rio_no_fim
from ecocity.nucleo.estado import Estado
from ecocity.nucleo.eventos import conhecidos
from ecocity.nucleo.indicadores import ids
from ecocity.nucleo.simulacao import receita
from ecocity.pesquisa.minimax import Analise, Avaliada, minimax

DERROTA = 1000.0  # mais do que qualquer diferença de IDS
DESEMPATE = 0.1  # na equipa: com a cidade mais fraca igual, conta um pouco a soma


def valor_do_dinheiro(estado: Estado, jogador: int) -> float:
    """Pontos pelo dinheiro que a cidade terá daqui a uns turnos, até à reserva que chega.

    O IDS não vê moedas. Sem isto, ninguém escolhia uma indústria pelo que ela rende.
    Perto do fim o dinheiro deixa de servir, e por isso vale cada vez menos.
    """
    opcoes, cidade = estado.regras["minimax"], estado.cidades[jogador]
    faltam = 0 if estado.resultado else estado.regras.turnos - estado.turno
    turnos = min(opcoes["turnos_do_dinheiro"], faltam)
    if turnos <= 0:
        return 0.0
    previsto = cidade.saldo + turnos * receita(estado, jogador)
    parte = turnos / opcoes["turnos_do_dinheiro"]
    return parte * opcoes["peso_dinheiro"] * min(opcoes["reserva"], previsto)


def proveito(estado: Estado, eu: int) -> float:
    """O que o de Utilidade maximiza: o seu IDS e o dinheiro de que ainda vai precisar."""
    return ids(estado, eu) + valor_do_dinheiro(estado, eu)


def vantagem(estado: Estado, eu: int) -> float:
    """Diferença de proveito, mais o rio, menos a multa de quem deve dinheiro."""
    if estado.rio <= 0:
        return -DERROTA  # perdem os dois
    opcoes, ele = estado.regras["minimax"], 1 - eu
    total = proveito(estado, eu) - proveito(estado, ele) + opcoes["peso_rio"] * estado.rio
    limite = estado.regras["economia"]["turnos_falencia"]
    for jogador, sinal in ((eu, -1), (ele, 1)):
        cidade = estado.cidades[jogador]
        if cidade.turnos_negativos >= limite:
            total += sinal * DERROTA
        elif cidade.saldo < 0:
            total += sinal * opcoes["multa_saldo"]
    return total


def bem_comum(estado: Estado, eu: int) -> float:
    """O valor de uma equipa: a cidade mais fraca, mais o rio. É igual para os dois.

    Conta o rio do fim da partida, e não o de hoje. Um mangal rende um ponto por turno:
    a duas jogadas de distância quase não se via, e o parceiro deixava-o para depois.
    """
    limite = estado.regras["economia"]["turnos_falencia"]
    if estado.rio <= 0 or any(c.turnos_negativos >= limite for c in estado.cidades):
        return -DERROTA
    notas, opcoes = [ids(estado, j) for j in (0, 1)], estado.regras["equipa"]
    multas = opcoes["multa_saldo"] * sum(c.saldo < 0 for c in estado.cidades)
    return min(notas) + DESEMPATE * sum(notas) + opcoes["peso_rio"] * rio_no_fim(estado) - multas


@contextmanager
def _sem_limpezas() -> Iterator[None]:
    """Adia a limpeza da memória do Python, que a meio da pesquisa demora e não liberta nada."""
    ligada = gc.isenabled()
    gc.disable()
    try:
        yield
    finally:
        if ligada:
            gc.enable()


class JogoDeCidades:
    """Mostra o EcoCity ao Minimax, visto por quem joga em ``raiz``."""

    def __init__(
        self,
        raiz: Estado,
        primeiras: list[Accao],
        base: Base,
        valor=vantagem,
        esperados=(),
        equipa: bool = False,
    ):
        self.equipa = equipa  # se os dois querem o mesmo
        self.esperados = esperados  # os edifícios preferidos do adversário
        self.raiz, self.primeiras, self.base = raiz, primeiras, base
        self.eu, self._valor = raiz.jogador, valor
        self._imaginados = [raiz]

    def jogadas(self, estado: Estado) -> list[Accao]:
        if estado is self.raiz:
            return self.primeiras
        return imaginar(estado, self.base, () if self.maximiza(estado) else self.esperados)

    def aplicar(self, estado: Estado, jogada: Accao) -> Estado:
        """O mesmo estado aparece em várias voltas da pesquisa: guarda-se."""
        chave = "depois de", jogada
        if chave not in estado.memo:
            estado.memo[chave] = aplicar_accao(estado, jogada)
            self._imaginados.append(estado.memo[chave])
        return estado.memo[chave]

    def esquecer(self) -> None:
        """Deita fora os futuros imaginados, sem esperar pela limpeza da memória."""
        for estado in self._imaginados:
            estado.memo.clear()

    def maximiza(self, estado: Estado) -> bool:
        return self.equipa or estado.jogador == self.eu

    def acabou(self, estado: Estado) -> bool:
        return estado.resultado is not None

    def valor(self, estado: Estado) -> float:
        """Mede-se sempre a cidade ao fim do dia.

        Quem joga primeiro imaginava estados a meio do turno, e o outro já com o dia
        vivido. Entre agentes iguais, isso dava 69 % das vitórias a quem jogava depois.
        """
        if estado.jogador == 1 and not self.acabou(estado):
            estado = self.aplicar(estado, Poupar())
        return self._valor(estado, self.eu)


class Minimax(Agente):
    """A sequência completa: a lógica diz o quê, o CSP diz onde, o Minimax compara."""

    nome = "minimax"
    valor = staticmethod(vantagem)
    equipa = False

    def __init__(self, base: Base, max_ms: float = inf, modelo: Modelo | None = None, semente=0):
        self.base, self.max_ms, self.modelo = base, max_ms, modelo
        self._acaso = Random(semente)  # só serve com folga
        self.forca: Forca | None = None  # muda-o quem ajusta o desafio
        self.ideias: tuple[Accao, ...] = ()  # as que pensou na vez do outro, da melhor à pior
        self._historicos = [Historico(j, base) for j in (0, 1)] if modelo else []

    def profundidade(self, estado: Estado) -> int:
        return self.forca.profundidade if self.forca else estado.regras["minimax"]["profundidade"]

    @property
    def folga(self) -> float:
        return self.forca.folga if self.forca else 0

    def observar(self, antes: Estado, accao: Accao, depois: Estado) -> None:
        for historico in self._historicos:
            historico.observar(antes, accao, depois)

    def _reconhecer(self, estado: Estado) -> tuple[EstiloPrevisto | None, list[str]]:
        """O estilo do adversário e, se houver confiança, os edifícios que ele prefere.

        O Equilibrado não prefere nenhum: reconhecê-lo não muda a pesquisa.
        """
        previsto = None
        if self.modelo:
            previsto = self.modelo.prever(self._historicos[1 - estado.jogador])
        if previsto is None or previsto.confianca < estado.regras["estilo"]["confianca"]:
            return previsto, []
        return previsto, estado.regras["estilos"][previsto.estilo]["favoritos"]

    def _escolher(self, analise: Analise) -> Avaliada:
        """A melhor jogada ou, com folga, uma sorteada entre as que ficam perto dela."""
        if not self.folga:
            return analise.melhor
        minimo = analise.melhor.valor - self.folga
        # Depois de um corte só se sabe o máximo que a jogada vale: essas não contam.
        return self._acaso.choice([a for a in analise.avaliadas if a.exacto and a.valor >= minimo])

    def antecipar(self, estado: Estado) -> tuple[Accao, ...]:
        """Pensa na vez do outro: que jogadas valem a pena, se ele não mudar quase nada.

        Tem mais tempo, por isso vê mais estados. ``decidir`` compara depois só as melhores, e
        com os mesmos nós chega mais fundo.
        """
        opcoes = estado.regras["minimax"]
        raiz = replace(estado, regras=estado.regras.estimadas, dias={}, eventos=conhecidos(estado))
        raiz = aplicar_accao(raiz, Poupar())
        if self.folga or raiz.resultado:
            return ()
        _, esperados = self._reconhecer(raiz)
        parecer, sitios = aconselhar(raiz, raiz.jogador, self.base), Sitios(raiz)
        primeiras = gerar(raiz, parecer, sitios, planear(raiz, parecer, sitios))
        jogo = JogoDeCidades(raiz, primeiras, self.base, self.valor, esperados, self.equipa)
        with _sem_limpezas():
            analise = minimax(
                jogo, raiz, self.profundidade(raiz), max_nos=opcoes["nos_a_antecipar"]
            )
            jogo.esquecer()
        return tuple(a.jogada for a in analise.avaliadas[: opcoes["ideias"]])

    def _com_ideias(self, primeiras: list[Accao]) -> list[Accao]:
        """Só as que já se tinham pensado, se ainda servirem. Senão, todas."""
        ideias = [accao for accao in self.ideias if accao in primeiras]
        return ideias if len(ideias) == len(self.ideias) > 0 else primeiras

    def decidir(self, estado: Estado) -> RegistoDecisao:
        comeco, opcoes = perf_counter(), estado.regras["minimax"]
        previsto, esperados = self._reconhecer(estado)
        parecer = aconselhar(estado, estado.jogador, self.base)
        sitios = Sitios(estado)
        plano = planear(estado, parecer, sitios)
        # Os futuros imaginados não partilham contas com a partida verdadeira.
        # Nem espreitam a agenda: só contam os eventos de que uma pessoa também já sabe.
        raiz = replace(estado, regras=estado.regras.estimadas, dias={}, eventos=conhecidos(estado))
        primeiras = self._com_ideias(gerar(estado, parecer, sitios, plano))
        jogo = JogoDeCidades(raiz, primeiras, self.base, self.valor, esperados, self.equipa)
        with _sem_limpezas():
            analise = minimax(
                jogo,
                raiz,
                self.profundidade(estado),
                cortes=opcoes["cortes_alfa_beta"],
                max_nos=opcoes["max_nos_minimax"],
                # A lógica e o CSP já gastaram parte do tempo.
                max_ms=self.max_ms - 1000 * (perf_counter() - comeco),
                folga=self.folga,
            )
            jogo.esquecer()
        tempo = 1000 * (perf_counter() - comeco)
        return RegistoDecisao(
            self.nome,
            estado,
            self._escolher(analise).jogada,
            parecer,
            plano,
            analise,
            estilo=previsto,
            estilo_usado=bool(esperados),
            forca=self.forca,
            tempo_ms=tempo,
        )


class Parceiro(Minimax):
    """A mesma pesquisa com outro objectivo: os dois lados maximizam o bem comum."""

    nome = "parceiro"
    valor = staticmethod(bem_comum)
    equipa = True

    def profundidade(self, estado: Estado) -> int:
        """Sem um lado que minimize não há cortes: a 3 jogadas não cabia no limite de nós."""
        return 2


class Utilidade(Minimax):
    """As mesmas candidatas, mas só olha uma jogada à frente e só para a sua cidade."""

    nome = "utilidade"
    valor = staticmethod(proveito)

    def profundidade(self, estado: Estado) -> int:
        return 1
