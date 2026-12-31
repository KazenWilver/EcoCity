"""Contas feitas antes de clicar: quanto custa, por onde passa a rua e se há saída."""

from dataclasses import replace
from typing import TYPE_CHECKING

from ecocity.interface.fichas import DEMOLIR, HUMANO, Medida, Previsao
from ecocity.nucleo.accoes import AccaoIlegal, Construir, planear_obra
from ecocity.nucleo.estradas import casas_novas, contar_saidas, procurar_estrada
from ecocity.nucleo.mapa import Casa
from ecocity.pesquisa.caminhos import PRIORIDADES

if TYPE_CHECKING:
    from ecocity.interface.sessao import Sessao


def prever(sessao: "Sessao", casa: Casa) -> Previsao:
    if sessao.escolha == DEMOLIR:
        edificio = sessao.estado.edificios.get(casa)
        if edificio is None:
            return Previsao(False, "Não há nenhum edifício nessa casa")
        if edificio.dono != HUMANO:
            return Previsao(False, "Esse edifício é do adversário")
        nome = sessao.regras.edificios[edificio.tipo].nome
        return Previsao(True, f"Demolir {nome}: grátis, mas não devolve dinheiro")
    try:
        obra = planear_obra(sessao.estado, Construir(sessao.escolha, casa))
    except AccaoIlegal as erro:
        return Previsao(False, str(erro))
    base = sessao.regras.edificios[sessao.escolha].custo
    texto = f"{base} moedas"
    if obra.custo != base:
        texto = f"{base} + {obra.custo - base} de estrada = {obra.custo} moedas"
    if not contar_saidas(sessao.estado, HUMANO, casa, 1):
        texto += ". Cuidado: tapa a última saída da tua rua"
    return Previsao(True, texto, obra.estrada)


def medir(sessao: "Sessao", casa: Casa) -> list[Medida]:
    estado = sessao.estado
    if not sessao.regras.mapa.pode_construir(HUMANO, casa) or not estado.livre(casa):
        return []
    medidas = []
    for algoritmo in PRIORIDADES:
        pesquisa = procurar_estrada(estado, HUMANO, casa, algoritmo)
        if pesquisa.caminho is None:
            return []
        novas = len(casas_novas(estado, pesquisa))
        moedas = novas * sessao.regras["economia"]["custo_estrada"]
        em_uso = algoritmo == sessao.regras["pesquisa"]["algoritmo"]
        medidas.append(Medida(algoritmo, em_uso, pesquisa, novas, moedas))
    return medidas


def procurar_saida(sessao: "Sessao") -> tuple[Casa, int] | None:
    """Se a tua rua ficou tapada, o edifício que abre mais casas ao sair, e quantas abre."""
    estado, ponte = sessao.estado, sessao.regras.mapa.entrada_da_ponte(HUMANO)
    if not sessao.vez_do_humano or contar_saidas(estado, HUMANO, ponte, 1):
        return None
    abertas, custos = {}, {}
    for casa, tipo in estado.do_jogador(HUMANO):
        edificio = sessao.regras.edificios[tipo]
        custos[casa] = (bool(edificio.moradores), edificio.custo)  # sem despejar ninguém
        restantes = {c: e for c, e in estado.edificios.items() if c != casa}
        sem_ele = replace(estado, edificios=restantes)
        abertas[casa] = contar_saidas(sem_ele, HUMANO, ponte)
    casa = min(abertas, key=lambda c: (-abertas[c], custos[c]), default=None)
    return (casa, abertas[casa]) if casa else None
