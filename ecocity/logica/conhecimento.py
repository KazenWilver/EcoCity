"""Lê ``config/conhecimento.toml`` e apanha os enganos antes de o jogo começar."""

from collections.abc import Iterable
from dataclasses import dataclass
from difflib import get_close_matches

from ecocity.configuracao import ErroConfiguracao, carregar
from ecocity.logica.motor import Regra, ler_regra
from ecocity.logica.percepcao import PREDICADOS, nomes_fixos
from ecocity.logica.termos import ErroLogica, Variavel
from ecocity.nucleo.regras import Regras

FICHEIRO = "conhecimento"

# Conclusões que são conselhos, da mais para a menos importante. O primeiro
# argumento é um edifício do catálogo; o segundo é para quem é o conselho.
URGENTE, EVITA, RECOMENDA, POUPA = "Urgente", "Evita", "Recomenda", "Poupa"
MELHORA = "Melhora"  # um edifício que já existe, em vez de um novo
CONSELHOS = (URGENTE, EVITA, RECOMENDA, MELHORA, POUPA)


@dataclass(frozen=True)
class Base:
    regras: tuple[Regra, ...]
    frases: dict[str, str]  # por predicado
    nomes: dict[str, str]  # por nome fixo


def _sugerir(nome: str, existentes: Iterable[str]) -> str:
    parecidos = get_close_matches(nome, list(existentes), n=1)
    return f". Querias dizer {parecidos[0]}?" if parecidos else ""


def _validar_regras(regras: tuple[Regra, ...], frases: Iterable[str], jogo: Regras) -> None:
    """Uma regra com um nome trocado nunca disparava, e ninguém dava por isso.

    Um predicado que ninguém conclui mas tem frase passa: é uma regra que se desligou.
    """
    argumentos = PREDICADOS | dict.fromkeys(CONSELHOS, 2)
    for regra in regras:
        argumentos.setdefault(regra.conclusao.predicado, len(regra.conclusao.termos))
    fixos = nomes_fixos(jogo)
    for regra in regras:
        for atomo in (*regra.premissas, regra.conclusao):
            nome = atomo.predicado
            if nome not in argumentos:
                if nome in frases:
                    continue
                dica = _sugerir(nome, argumentos)
                raise ErroLogica(f"{regra.id}: ninguém conclui nem percebe {nome}{dica}")
            if len(atomo.termos) != argumentos[nome]:
                raise ErroLogica(f"{regra.id}: {nome} leva {argumentos[nome]} argumento(s)")
            for termo in atomo.termos:
                if not isinstance(termo, Variavel) and termo not in fixos:
                    raise ErroLogica(f"{regra.id}: não existe {termo!r}{_sugerir(termo, fixos)}")
        edificio = regra.conclusao.termos[0]
        if regra.conclusao.predicado in CONSELHOS and not isinstance(edificio, Variavel):
            if edificio not in jogo.edificios:
                raise ErroLogica(f"{regra.id}: um conselho é sobre um edifício, não {edificio!r}")


def _validar_frases(frases: dict[str, str]) -> None:
    for predicado, frase in frases.items():
        try:
            frase.format("um", "dois")
        except (AttributeError, IndexError, KeyError, ValueError) as erro:
            raise ErroLogica(f"a frase de {predicado} só pode usar {{0}} e {{1}}") from erro


def ler_base(dados: dict, jogo: Regras) -> Base:
    try:
        regras = tuple(ler_regra(id, str(texto)) for id, texto in dados.get("regras", {}).items())
        frases, nomes = dados.get("frases", {}), dados.get("nomes", {})
        _validar_regras(regras, frases, jogo)
        _validar_frases(frases)
    except ErroLogica as erro:
        raise ErroConfiguracao(f"{FICHEIRO}.toml: {erro}") from erro
    return Base(regras, frases, nomes)


def carregar_base(jogo: Regras) -> Base:
    return ler_base(carregar(FICHEIRO), jogo)
