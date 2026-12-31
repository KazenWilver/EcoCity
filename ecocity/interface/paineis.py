"""Barra do topo, painel dos seis indicadores e espaço do Raio-X."""

from dataclasses import astuple

import pygame

from ecocity.interface import tema
from ecocity.interface.disposicao import AJUDA, INDICADORES, PESQUISA, RAIO_X, TOPO
from ecocity.interface.sessao import HUMANO, RIVAL, Sessao
from ecocity.nucleo.ambiente import rio_seguinte
from ecocity.nucleo.mapa import Casa

NOMES = (
    "Habitação",
    "Transportes",
    "Água",
    "Energia",
    "Espaços verdes",
    "Qualidade de vida",
)


ALGORITMOS = {"bfs": "BFS", "dfs": "DFS", "ucs": "UCS", "gulosa": "Gulosa", "a_estrela": "A*"}


def _moldura(ecra: pygame.Surface, rect: pygame.Rect, titulo: str) -> None:
    pygame.draw.rect(ecra, tema.PAINEL, rect, border_radius=10)
    tema.escrever(ecra, titulo, (rect.x + 14, rect.y + 9), 16, negrito=True)


def _barra(ecra: pygame.Surface, rect: pygame.Rect, valor: float, cor: tuple) -> None:
    pygame.draw.rect(ecra, tema.FUNDO, rect, border_radius=3)
    if valor > 0:
        cheio = pygame.Rect(rect.x, rect.y, max(2, round(rect.w * valor / 100)), rect.h)
        pygame.draw.rect(ecra, cor, cheio, border_radius=3)


def _cidade(ecra: pygame.Surface, sessao: Sessao, jogador: int, x: int) -> None:
    cidade, resumo = sessao.estado.cidades[jogador], sessao.resumos[jogador]
    nome = "A tua cidade" if jogador == HUMANO else "Rival"
    tema.escrever(ecra, nome, (x, 7), 14, tema.JOGADORES[jogador], True)
    negativos = cidade.turnos_negativos
    if negativos:
        limite = sessao.regras["economia"]["turnos_falencia"]
        texto = f"{tema.moedas(cidade.saldo)} · falência: {negativos} de {limite}"
        cor = tema.RECUSA
    else:
        texto = f"{tema.moedas(cidade.saldo)} ({tema.com_sinal(resumo.receita)} por turno)"
        cor = tema.TEXTO
    tema.escrever(ecra, texto, (x, 26), 15, cor)


def topo(ecra: pygame.Surface, sessao: Sessao, rato) -> None:
    ecra.fill(tema.PAINEL, TOPO)
    estado = sessao.estado
    tema.escrever(ecra, "EcoCity", (16, TOPO.centery), 24, tema.DESTAQUE, True, "midleft")
    turno = f"Turno {estado.turno} de {sessao.regras.turnos}"
    tema.escrever(ecra, turno, (136, TOPO.centery), 18, negrito=True, ancora="midleft")
    _cidade(ecra, sessao, HUMANO, 300)
    _cidade(ecra, sessao, RIVAL, 580)

    tema.escrever(ecra, "Saúde do rio", (860, 7), 14, tema.RIO_LIMPO, True)
    cor = tema.misturar(tema.RIO_MORTO, tema.RIO_LIMPO, estado.rio / 100)
    _barra(ecra, pygame.Rect(860, 30, 150, 12), estado.rio, cor)
    variacao = round(rio_seguinte(estado) - estado.rio, 1)
    texto = tema.numero(estado.rio)
    if variacao:
        texto += f" ({tema.com_sinal(variacao)})"
    cor = tema.RECUSA if variacao < 0 else tema.TEXTO
    tema.escrever(ecra, texto, (1018, 36), 15, cor, ancora="midleft")

    sobre = AJUDA.collidepoint(rato)
    pygame.draw.rect(ecra, tema.CONTORNO if sobre else tema.PAINEL_CLARO, AJUDA, border_radius=6)
    tema.escrever(ecra, "Ajuda", AJUDA.center, 15, negrito=True, ancora="center")


def _contas(sessao: Sessao) -> tuple[str, ...]:
    """O porquê de cada nota da tua cidade, em poucas palavras."""
    resumo = sessao.resumos[HUMANO]
    b = resumo.balanco
    if not b.moradores:
        return ("sem moradores ainda",) + ("",) * 5
    limpa = 100 * b.energia_renovavel / b.energia_oferta if b.energia_oferta else 0
    return (
        f"{b.lugares} lugares para {b.procura_habitacao}",
        f"{resumo.empregados} de {resumo.procuram_emprego} com emprego",
        f"produz {b.agua_oferta:.0f}, gasta {b.agua_procura}",
        f"produz {b.energia_oferta}, gasta {b.energia_procura}, {limpa:.0f} % limpa",
        "ar limpo e parques perto",
        f"{b.moradores} moradores, {resumo.sairam} já saíram",
    )


def indicadores(ecra: pygame.Surface, sessao: Sessao) -> None:
    area = INDICADORES
    _moldura(ecra, area, "Índice de Desenvolvimento (IDS)")
    colunas = (area.right - 78, area.right - 14)
    for x, jogador, nome in zip(colunas, (HUMANO, RIVAL), ("Tu", "Rival"), strict=True):
        cor = tema.JOGADORES[jogador]
        tema.escrever(ecra, nome, (x, area.y + 8), 13, cor, True, "topright")
        ids = tema.numero(sessao.resumos[jogador].ids)
        tema.escrever(ecra, ids, (x, area.y + 23), 19, tema.TEXTO, True, "topright")

    notas = [astuple(resumo.indicadores) for resumo in sessao.resumos]
    pior = min(notas[HUMANO])
    linhas = zip(NOMES, _contas(sessao), *notas, strict=True)
    for i, (nome, conta, minha, dele) in enumerate(linhas):
        y = area.y + 54 + 33 * i
        fraco = minha == pior and sessao.resumos[HUMANO].ids > 0
        cor = tema.DESTAQUE if fraco else tema.TEXTO
        tema.escrever(ecra, nome, (area.x + 14, y - 2), 14, cor, True)
        tema.escrever(ecra, conta, (area.x + 14, y + 14), 12, tema.TEXTO_FRACO)
        barra = pygame.Rect(area.x + 204, y + 2, 114, 9)
        _barra(ecra, barra, minha, tema.JOGADORES[HUMANO])
        _barra(ecra, barra.move(0, 13), dele, tema.JOGADORES[RIVAL])
        for x, nota in zip(colunas, (minha, dele), strict=True):
            tema.escrever(ecra, f"{nota:.0f}", (x, y + 12), 16, cor, ancora="midright")
            cor = tema.TEXTO


def _pesquisa(ecra: pygame.Surface, sessao: Sessao, casa: Casa | None) -> None:
    """Compara os cinco algoritmos na casa por baixo do rato."""
    area = RAIO_X
    _moldura(ecra, area, "Pesquisa da estrada")
    x, y = area.x + 14, area.y + 38
    medidas = sessao.comparar_algoritmos(casa) if casa else []
    if not medidas:
        texto = "Passa o rato por uma casa livre do teu lado."
        tema.escrever(ecra, texto, (x, y), 14, tema.TEXTO_FRACO)
        return
    peso = f"{sessao.regras['pesquisa']['peso_heuristica']:g}".replace(".", ",")
    texto = f"Da casa {casa} até à ponte, com w = {peso} no A*:"
    tema.escrever(ecra, texto, (x, y), 14, tema.TEXTO_FRACO)

    colunas = [area.x + dx for dx in (222, 280, 348, 418)]
    for coluna, titulo in zip(colunas, ("Nós", "Custo", "Rua nova", "Moedas"), strict=True):
        tema.escrever(ecra, titulo, (coluna, y + 28), 13, tema.TEXTO_FRACO, ancora="topright")
    for i, medida in enumerate(medidas):
        linha = y + 50 + 25 * i
        cor = tema.DESTAQUE if medida.em_uso else tema.TEXTO
        nome = ALGORITMOS[medida.algoritmo] + (" (em uso)" if medida.em_uso else "")
        tema.escrever(ecra, nome, (x, linha), 15, cor, medida.em_uso)
        valores = (
            len(medida.pesquisa.explorados),
            round(medida.pesquisa.custo),
            medida.casas_novas,
            medida.moedas,
        )
        for coluna, valor in zip(colunas, valores, strict=True):
            tema.escrever(ecra, str(valor), (coluna, linha), 15, cor, medida.em_uso, "topright")
    texto = "Os números no mapa são a ordem de visita. Muda-se em ia.toml."
    tema.escrever(ecra, texto, (x, y + 186), 13, tema.TEXTO_FRACO)


def _botao_pesquisa(ecra: pygame.Surface, sessao: Sessao, rato) -> None:
    sobre = PESQUISA.collidepoint(rato)
    cor = tema.CONTORNO if sobre else tema.PAINEL_CLARO
    pygame.draw.rect(ecra, cor, PESQUISA, border_radius=6)
    texto = "F2: ver Raio-X" if sessao.ver_pesquisa else "F2: ver pesquisa"
    tema.escrever(ecra, texto, PESQUISA.center, 13, negrito=True, ancora="center")


def raio_x(ecra: pygame.Surface, sessao: Sessao, casa: Casa | None, rato) -> None:
    """Raio-X do rival ou, com F2, a pesquisa da estrada na casa por baixo do rato."""
    if sessao.ver_pesquisa:
        _pesquisa(ecra, sessao, casa)
    else:
        _raio_x_do_rival(ecra, sessao)
    _botao_pesquisa(ecra, sessao, rato)


def _raio_x_do_rival(ecra: pygame.Surface, sessao: Sessao) -> None:
    """As técnicas de IA do rival vão preenchê-lo na Parte 7."""
    area = RAIO_X
    _moldura(ecra, area, "Raio-X do rival")
    x, y = area.x + 14, area.y + 38
    ultima = sessao.ultima_do_rival
    if ultima is None:
        tema.escrever(ecra, "O rival ainda não jogou.", (x, y), 14, tema.TEXTO_FRACO)
        return
    tema.escrever(ecra, ultima.texto, (x, y), 16, tema.JOGADORES[RIVAL], True)
    porque = f"Porquê: sorteou uma de {ultima.opcoes} acções permitidas."
    tema.escrever(ecra, porque, (x, y + 22), 14)
    tema.escrever(ecra, "Este rival ainda joga ao acaso.", (x, y + 42), 14, tema.TEXTO_FRACO)

    tema.escrever(ecra, "Últimas jogadas", (x, y + 76), 14, negrito=True)
    for i, jogada in enumerate(reversed(sessao.jogadas[-6:])):
        linha = y + 98 + 20 * i
        quem = "Tu" if jogada.jogador == HUMANO else "Rival"
        tema.escrever(ecra, f"Turno {jogada.turno}", (x, linha), 13, tema.TEXTO_FRACO)
        cor = tema.JOGADORES[jogada.jogador]
        tema.escrever(ecra, quem, (x + 70, linha), 13, cor, True)
        tema.escrever(ecra, jogada.texto, (x + 116, linha), 13)
