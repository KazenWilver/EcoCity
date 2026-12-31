"""Chegar, lembrar, mudar de habitação e sair: o que fica de um turno para o outro."""

from collections.abc import Iterable
from dataclasses import replace

from ecocity.agentes.cidadao import bairros, ocupar
from ecocity.nucleo.estado import Cidadao, Estado
from ecocity.nucleo.mapa import Casa


class _Habitacoes:
    """Lugares e vagas que vão mudando enquanto os cidadãos decidem, um a um."""

    def __init__(self, estado: Estado, jogador: int):
        self.bairros = bairros(estado, jogador)
        self.vagas = self.bairros.vagas
        self.livres = dict(self.bairros.lugares)
        for morador in self.bairros.moradores:
            self.livres[morador.habitacao] -= 1

    def melhor(self, cidadao: Cidadao, excepto: Casa | None = None) -> tuple[Casa, float] | None:
        """A habitação com lugar onde o cidadão teria maior utilidade."""
        hipoteses = [
            (casa, self.bairros.decidir(cidadao, casa, self.vagas).escolhida.utilidade)
            for casa, livres in self.livres.items()
            if livres > 0 and casa != excepto
        ]
        return max(hipoteses, key=lambda h: h[1], default=None)

    def instalar(self, cidadao: Cidadao, casa: Casa) -> Cidadao:
        self.livres[casa] -= 1
        ocupar(self.vagas, self.bairros.decidir(cidadao, casa, self.vagas))
        return replace(cidadao, habitacao=casa, turnos_mal=0)


def _com_moradores(estado: Estado, jogador: int, moradores: Iterable, sairam: int = 0) -> Estado:
    cidades = list(estado.cidades)
    antes = cidades[jogador]
    cidades[jogador] = replace(antes, moradores=tuple(moradores), sairam=antes.sairam + sairam)
    return replace(estado, cidades=tuple(cidades))


def povoar(estado: Estado, jogador: int) -> Estado:
    """Chega gente enquanto houver lugar e procura. Quem saiu já gastou a sua vez."""
    cidade, regras = estado.cidades[jogador], estado.regras["cidadaos"]
    contas = bairros(estado, jogador).contas
    vieram = len(cidade.moradores) + cidade.sairam
    lugares = contas.lugares - len(cidade.moradores)
    quantos = min(lugares, contas.procura_habitacao - vieram)
    if quantos <= 0:
        return estado

    habitacoes = _Habitacoes(estado, jogador)
    novos = []
    for numero in range(vieram + 1, vieram + quantos + 1):
        perfil = regras["chegada"][(numero - 1) % len(regras["chegada"])]
        cidadao = Cidadao(numero, perfil, None, regras["satisfacao_inicial"])
        casa, _ = habitacoes.melhor(cidadao)
        novos.append(habitacoes.instalar(cidadao, casa))
    return _com_moradores(estado, jogador, (*cidade.moradores, *novos))


def demolir_habitacao(estado: Estado, jogador: int, casa: Casa) -> Estado:
    """Tira a habitação do mapa. Os moradores procuram outra; quem não encontra, sai."""
    moradores = estado.cidades[jogador].moradores
    ficam = [c for c in moradores if c.habitacao != casa]
    edificios = {c: e for c, e in estado.edificios.items() if c != casa}
    novo = _com_moradores(replace(estado, edificios=edificios), jogador, ficam)

    habitacoes = _Habitacoes(novo, jogador)
    for cidadao in moradores:
        if cidadao.habitacao == casa and (melhor := habitacoes.melhor(cidadao)):
            ficam.append(habitacoes.instalar(cidadao, melhor[0]))
    ficam.sort(key=lambda c: c.numero)  # mudar de habitação não faz perder a vez
    return _com_moradores(novo, jogador, ficam, sairam=len(moradores) - len(ficam))


def viver_dia(estado: Estado, jogador: int) -> Estado:
    """Cada cidadão junta o dia à memória. Quem está mal há muito tempo muda ou sai."""
    moradores, regras = estado.cidades[jogador].moradores, estado.regras["cidadaos"]
    memoria = regras["memoria"]
    habitacoes = _Habitacoes(estado, jogador)
    ficam = []
    for cidadao, decisao in zip(moradores, habitacoes.bairros.decisoes, strict=True):
        hoje = decisao.escolhida.utilidade
        satisfacao = memoria * cidadao.satisfacao + (1 - memoria) * hoje
        mal = cidadao.turnos_mal + 1 if satisfacao < regras["limiar"] else 0
        cidadao = replace(cidadao, satisfacao=satisfacao, turnos_mal=mal)
        if mal >= regras["paciencia"]:
            # Larga o emprego e o lugar antes de comparar habitações.
            ocupar(habitacoes.vagas, decisao, -1)
            habitacoes.livres[cidadao.habitacao] += 1
            melhor = habitacoes.melhor(cidadao, excepto=cidadao.habitacao)
            if melhor is None or melhor[1] < hoje + regras["melhoria_minima"]:
                continue  # sai da cidade
            cidadao = habitacoes.instalar(cidadao, melhor[0])
        ficam.append(cidadao)
    return _com_moradores(estado, jogador, ficam, sairam=len(moradores) - len(ficam))
