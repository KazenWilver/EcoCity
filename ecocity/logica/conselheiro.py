"""O Willfredy: percebe a cidade, deduz o que está mal e explica cada conselho."""

import re
from collections import defaultdict
from dataclasses import dataclass

from ecocity.logica.conhecimento import CONSELHOS, MELHORA, RECOMENDA, URGENTE, Base
from ecocity.logica.motor import Inferencia, encadear
from ecocity.logica.percepcao import Factos, cidade, perceber
from ecocity.logica.termos import Atomo, Termo
from ecocity.nucleo.estado import Estado
from ecocity.nucleo.mapa import Casa


@dataclass(frozen=True)
class Conselho:
    """O que fazer com um tipo de edifício. Cada facto é um sítio que o justifica."""

    grau: str  # Urgente, Evita, Recomenda, Melhora ou Poupa
    tipo: str
    factos: tuple[Atomo, ...]


@dataclass(frozen=True)
class Porque:
    """Um ramo da explicação: um facto e aquilo de que ele depende."""

    facto: Atomo
    frase: str
    regra: str | None  # ``None``: não foi deduzido, foi percebido
    outras_razoes: int
    ramos: tuple["Porque", ...]

    @property
    def altura(self) -> int:
        """Quantas regras seguidas foram precisas."""
        return 1 + max(r.altura for r in self.ramos) if self.ramos else 0


_CONTRACOES = {
    ("de", "a"): "da", ("de", "o"): "do", ("em", "a"): "na", ("em", "o"): "no",
    ("a", "a"): "à", ("a", "o"): "ao",
}  # fmt: skip


def _contrair(frase: str) -> str:
    """``em a habitação`` passa a ``na habitação``."""
    return re.sub(r"\b(de|em|a) (a|o)\b", lambda m: _CONTRACOES[m.group(1, 2)], frase)


@dataclass(frozen=True)
class Parecer:
    """O que o Willfredy pensa de uma cidade num momento."""

    estado: Estado
    jogador: int
    base: Base
    percebidos: Factos
    saber: Inferencia
    conselhos: tuple[Conselho, ...]
    # Como se chamam nas frases: a própria e a outra.
    cidades: tuple[str, str] = ("a tua cidade", "a cidade do rival")

    @property
    def urgentes(self) -> int:
        return sum(c.grau == URGENTE for c in self.conselhos)

    @property
    def a_construir(self) -> tuple[Conselho, ...]:
        """Os conselhos que pedem um edifício, do mais importante para o menos."""
        return tuple(c for c in self.conselhos if c.grau in (URGENTE, RECOMENDA))

    @property
    def a_melhorar(self) -> tuple[Conselho, ...]:
        """Os conselhos que pedem a melhoria de um edifício que já existe."""
        return tuple(c for c in self.conselhos if c.grau == MELHORA)

    @property
    def a_seguir(self) -> tuple[Conselho, ...]:
        """Tudo o que se pode fazer já, por ordem de importância."""
        return tuple(c for c in self.conselhos if c.grau in (URGENTE, RECOMENDA, MELHORA))

    def nome(self, termo: Termo) -> str:
        """Como se diz um argumento: uma casa pelo edifício que lá está."""
        if isinstance(termo, tuple):
            tipo = self.estado.edificios[termo].tipo
            artigo, _, resto = self._nome_do_tipo(tipo).partition(" ")
            return f"{artigo.removeprefix('um') or 'o'} {resto} {termo}"
        if termo == cidade(self.jogador):
            return self.cidades[0]
        if termo == cidade(1 - self.jogador):
            return self.cidades[1]
        return self._nome_do_tipo(termo)

    def _nome_do_tipo(self, tipo: str) -> str:
        catalogo = self.estado.regras.edificios
        return self.base.nomes.get(tipo, catalogo[tipo].nome if tipo in catalogo else tipo)

    def dizer(self, facto: Atomo) -> str:
        """O facto numa frase, com a medida entre parênteses. Sem frase, fica como está."""
        modelo = self.base.frases.get(facto.predicado)
        if modelo is None:
            return str(facto)
        frase = _contrair(modelo.format(*map(self.nome, facto.termos)))
        medida = self.percebidos.get(facto)
        return f"{frase} ({medida})" if medida else frase

    def razoes(self, facto: Atomo) -> int:
        """Quantas provas tem um facto. Zero se foi percebido."""
        return len(self.saber.provas[facto]) if self.saber.prova(facto) else 0

    def porque(self, facto: Atomo, razao: int = 0) -> Porque:
        """A árvore que justifica um facto, até aos números da cidade.

        A razão 0 é a mais curta. Os ramos seguem sempre a sua razão mais curta.
        """
        prova = self.saber.provas[facto][razao] if self.saber.prova(facto) else None
        return Porque(
            facto=facto,
            frase=self.dizer(facto),
            regra=prova.regra.id if prova else None,
            outras_razoes=max(0, self.razoes(facto) - 1),
            ramos=tuple(self.porque(p) for p in prova.premissas) if prova else (),
        )

    def casas(self, facto: Atomo, razao: int = 0) -> set[Casa]:
        """As casas do mapa de que a explicação fala."""
        por_ver, casas = [self.porque(facto, razao)], set()
        while por_ver:
            ramo = por_ver.pop()
            casas.update(t for t in ramo.facto.termos if isinstance(t, tuple))
            por_ver += ramo.ramos
        return casas


def _juntar_conselhos(estado: Estado, jogador: int, saber: Inferencia) -> tuple[Conselho, ...]:
    """Um conselho por edifício e grau. Se é urgente, já não se diz que convém.

    Em cada grau, primeiro o que afecta a cidade toda; depois, o que serve mais habitações.
    """
    juntos: dict[tuple[str, str], list[Atomo]] = defaultdict(list)
    vizinha = cidade(1 - jogador)
    for facto in saber.conclusoes:
        if facto.predicado in CONSELHOS:
            tipo, alvo = facto.termos
            if tipo in estado.regras.edificios and alvo != vizinha:
                juntos[facto.predicado, tipo].append(facto)

    def importancia(chave: tuple[str, str]) -> tuple[int, bool, int]:
        factos = juntos[chave]
        so_habitacoes = all(isinstance(f.termos[1], tuple) for f in factos)
        return CONSELHOS.index(chave[0]), so_habitacoes, -len(factos)

    return tuple(
        Conselho(grau, tipo, tuple(juntos[grau, tipo]))
        for grau, tipo in sorted(juntos, key=importancia)
        if grau != RECOMENDA or (URGENTE, tipo) not in juntos
    )


def aconselhar(estado: Estado, jogador: int, base: Base) -> Parecer:
    """O agente lógico completo: perceber, deduzir e aconselhar."""
    percebidos = perceber(estado, jogador)
    saber = encadear(percebidos, base.regras)
    conselhos = _juntar_conselhos(estado, jogador, saber)
    return Parecer(estado, jogador, base, percebidos, saber, conselhos)
