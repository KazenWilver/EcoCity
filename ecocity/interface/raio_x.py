"""O Raio-X da IA: que técnicas levaram a uma jogada. Só lê o ``RegistoDecisao``."""

import pygame

from ecocity.agentes.presidentes import AGENTES
from ecocity.agentes.registo import RegistoDecisao
from ecocity.agentes.rival import DERROTA
from ecocity.interface import tema
from ecocity.interface.disposicao import ANTERIOR, PORQUE, PROXIMA, RAIO_X, linha_da_candidata
from ecocity.interface.kianda import GRAUS
from ecocity.interface.sessao import Jogada, Sessao
from ecocity.nucleo.accoes import Accao, Construir, Demolir, Poupar
from ecocity.nucleo.mapa import Casa
from ecocity.pesquisa.minimax import Avaliada

ALGORITMOS = {"bfs": "BFS", "dfs": "DFS", "ucs": "UCS", "gulosa": "Gulosa", "a_estrela": "A*"}
MAX_CANDIDATAS = 4  # as que cabem no painel
LARGURA_TEXTO = RAIO_X.w - 94  # à direita do nome de cada passo
NOMES_CURTOS = {"reciclagem": "Reciclagem"}  # os que não cabem na tabela


def _contar(quantos: int, um: str, muitos: str) -> str:
    return f"{quantos} {um if quantos == 1 else muitos}"


def descrever(registo: RegistoDecisao, accao: Accao | None) -> str:
    """``Escola (3, 8)``."""
    regras, edificios = registo.estado.regras, registo.estado.edificios
    match accao:
        case Construir(tipo, casa):
            return f"{regras.edificios[tipo].nome} {casa}"
        case Demolir(casa):
            return f"Demolir {regras.edificios[edificios[casa].tipo].nome} {casa}"
        case Poupar():
            return "Poupar"
        case _:
            return "—"


def abreviar(registo: RegistoDecisao, accao: Accao | None) -> str:
    """O mesmo, para caber numa coluna da tabela."""
    match accao:
        case Construir(tipo, casa) if tipo in NOMES_CURTOS:
            return f"{NOMES_CURTOS[tipo]} {casa}"
        case Demolir(casa):
            return f"Demolir {casa}"
        case _:
            return descrever(registo, accao)


def problema(registo: RegistoDecisao) -> list[str]:
    """O facto que a lógica encontrou e a regra que pediu este edifício."""
    parecer, conselho = registo.parecer, registo.conselho
    if parecer is None:
        return ["Não usa a lógica.", f"Sorteou uma de {registo.sorteadas} jogadas permitidas."]
    if conselho is None:
        quantos = _contar(len(parecer.a_construir), "edifício", "edifícios")
        if isinstance(registo.accao, Construir):
            return ["Nenhuma regra pedia este edifício.", "Entrou na comparação como alternativa."]
        if isinstance(registo.accao, Demolir):
            return ["É o que mais polui as habitações da cidade.", "Entrou como alternativa."]
        if registo.analise is None:
            return [f"As regras pediam {quantos}.", "Nenhum era possível agora."]
        return [f"As regras pediam {quantos}.", "Guardar o dinheiro teve o melhor valor."]
    porque = parecer.porque(conselho.factos[0])
    regra = f"Regra {porque.regra}: {GRAUS[conselho.grau].lower()}"
    if len(conselho.factos) > 1:
        regra += f" ({len(conselho.factos)} motivos)"
    frase = porque.ramos[0].frase.replace("habitação (", "casa (")
    linhas = tema.partir(frase[0].upper() + frase[1:], LARGURA_TEXTO, 13)
    if len(linhas) == 1:
        return [linhas[0], regra]
    return [linhas[0], f"{linhas[1]}. {regra}"]


def sitios(registo: RegistoDecisao) -> list[str]:
    """O plano conjunto do CSP e se a jogada o seguiu."""
    plano = registo.plano
    if registo.parecer is None:
        return ["Não procurou: a casa também foi sorteada."]
    if registo.analise is None:
        return ["Não fez plano: usou a casa com mais pontos."]
    if not registo.parecer.a_construir:
        return ["Sem plano: a lógica não pediu nenhum edifício."]
    if plano is None:
        return ["Sem plano: nenhum edifício pedido tinha onde ficar."]
    linhas = [
        f"CSP: {_contar(len(plano.tipos), 'edifício', 'edifícios')} num só plano, "
        f"{_contar(plano.nos, 'nó', 'nós')}, "
        f"{_contar(plano.retrocessos, 'retrocesso', 'retrocessos')}"
    ]
    if registo.segue_o_plano:
        linhas.append("Construiu na casa do plano.")
    elif isinstance(registo.accao, Construir) and registo.accao.tipo in plano.tipos:
        linhas.append("Outra casa teve melhor valor do que a do plano.")
    else:
        linhas.append("Esta jogada não estava no plano.")
    return linhas


def estrada(registo: RegistoDecisao) -> str:
    """O caminho que o jogo construiu com a jogada."""
    obra = registo.obra
    if obra is None:
        return "Esta jogada não precisa de estrada."
    regras = registo.estado.regras
    algoritmo = ALGORITMOS[regras["pesquisa"]["algoritmo"]]
    trabalho = f"{algoritmo}: {_contar(len(obra.pesquisa.explorados), 'nó', 'nós')}"
    if not obra.estrada:
        return f"{trabalho}. Já havia rua à porta."
    moedas = len(obra.estrada) * regras["economia"]["custo_estrada"]
    novas = _contar(len(obra.estrada), "casa nova", "casas novas")
    return f"{trabalho}. {novas}, {moedas} moedas."


def valor(avaliada: Avaliada) -> str:
    """Com "≤" se um corte só provou o máximo que a jogada podia valer."""
    if abs(avaliada.valor) > DERROTA / 2:
        return "ganha" if avaliada.valor > 0 else "perde"
    numero = tema.numero(avaliada.valor).replace("-", "−")
    return numero if avaliada.exacto else f"≤ {numero}"


def trabalho(registo: RegistoDecisao) -> str:
    """O esforço da pesquisa, numa linha."""
    analise = registo.analise
    segundos = f"{max(0.1, registo.tempo_ms / 1000):.1f} s".replace(".", ",")
    if registo.tempo_ms < 100:
        segundos = f"menos de {segundos}"
    return (
        f"{_contar(analise.profundidade, 'jogada', 'jogadas')} à frente, "
        f"{_contar(analise.nos, 'nó', 'nós')}, "
        f"{_contar(analise.cortados, 'ramo cortado', 'ramos cortados')}, {segundos}"
    )


def _titulo(sessao: Sessao) -> str:
    if sessao.demo:
        agente = f": {AGENTES[sessao.vista.registo.agente][0]}" if sessao.vista else ""
        return f"Raio-X da IA{agente}"
    return f"Raio-X do rival ({AGENTES[sessao.rival][0]})"


def _botao(ecra: pygame.Surface, rect: pygame.Rect, texto: str, activo: bool, rato) -> None:
    cor = tema.CONTORNO if activo and rect.collidepoint(rato) else tema.PAINEL_CLARO
    pygame.draw.rect(ecra, cor, rect, border_radius=5)
    letra = tema.TEXTO if activo else tema.CONTORNO
    tema.escrever(ecra, texto, rect.center, 13, letra, True, "center")


def _seta(ecra: pygame.Surface, rect: pygame.Rect, sentido: int, activo: bool, rato) -> None:
    """Desenhada, porque nem todas as letras têm o símbolo."""
    _botao(ecra, rect, "", activo, rato)
    x, y = rect.center
    pontos = [(x + 5 * sentido, y), (x - 4 * sentido, y - 5), (x - 4 * sentido, y + 5)]
    pygame.draw.polygon(ecra, tema.TEXTO if activo else tema.CONTORNO, pontos)


def _jogada(ecra: pygame.Surface, sessao: Sessao, jogada: Jogada, rato) -> None:
    """Que jogada se explica, com as setas para as outras."""
    registo = jogada.registo
    _seta(ecra, ANTERIOR, -1, sessao.revista != 0, rato)
    _seta(ecra, PROXIMA, 1, sessao.revista is not None, rato)
    x, y = PROXIMA.right + 10, ANTERIOR.y + 1
    texto = f"Turno {jogada.turno}"
    if sessao.demo:
        texto += f", cidade {jogada.jogador + 1}"
    rect = tema.escrever(ecra, f"{texto}:", (x, y + 1), 13, tema.TEXTO_FRACO)
    texto = descrever(registo, registo.accao)
    cor = tema.JOGADORES[jogada.jogador]
    rect = tema.escrever(ecra, texto, (rect.right + 6, y), 14, cor, True)
    if registo.obra and not sessao.demo:
        texto = f"−{registo.obra.custo} moedas"
        tema.escrever(ecra, texto, (rect.right + 8, y + 1), 13, tema.TEXTO_FRACO)


def _passo(ecra: pygame.Surface, nome: str, linhas: list[str], y: int) -> None:
    tema.escrever(ecra, nome, (RAIO_X.x + 14, y), 13, tema.DESTAQUE, True)
    for i, linha in enumerate(linhas):
        cor = tema.TEXTO if i == 0 else tema.TEXTO_FRACO
        tema.escrever(ecra, linha, (RAIO_X.x + 84, y + 17 * i), 13, cor)


def _comparacao(ecra: pygame.Surface, registo: RegistoDecisao, rato) -> None:
    y = linha_da_candidata(0).y - 17
    if registo.analise is None:
        _passo(ecra, "Escolha", ["Não comparou jogadas nem previu a resposta."], y)
        return
    x, coluna, resposta = RAIO_X.x + 14, RAIO_X.x + 232, RAIO_X.x + 246
    preve = registo.analise.profundidade > 1
    tema.escrever(ecra, "Comparação", (x, y), 13, tema.DESTAQUE, True)
    titulo = "Valor" if registo.agente == "minimax" else "IDS"
    tema.escrever(ecra, titulo, (coluna, y), 13, tema.TEXTO_FRACO, ancora="topright")
    if preve:
        tema.escrever(ecra, "Resposta esperada", (resposta, y), 13, tema.TEXTO_FRACO)
    for i, avaliada in enumerate(registo.analise.avaliadas[:MAX_CANDIDATAS]):
        linha, eleita = linha_da_candidata(i), i == 0
        if linha.collidepoint(rato):
            pygame.draw.rect(ecra, tema.PAINEL_CLARO, linha, border_radius=4)
        cor = tema.DESTAQUE if eleita else tema.TEXTO
        texto = abreviar(registo, avaliada.jogada)
        tema.escrever(ecra, texto, (x, linha.y), 13, cor, eleita)
        tema.escrever(ecra, valor(avaliada), (coluna, linha.y), 13, cor, eleita, "topright")
        if preve:
            texto = abreviar(registo, avaliada.resposta)
            tema.escrever(ecra, texto, (resposta, linha.y), 13, tema.TEXTO_FRACO)
    y = linha_da_candidata(MAX_CANDIDATAS).y + 1
    tema.escrever(ecra, trabalho(registo), (x, y), 13, tema.TEXTO_FRACO)


def casa_em(sessao: Sessao, rato) -> Casa | None:
    """A casa da jogada comparada que está por baixo do rato, para a realçar no mapa."""
    if not (sessao.raio_x_a_vista and sessao.vista):
        return None
    analise = sessao.vista.registo.analise
    for i, avaliada in enumerate(analise.avaliadas[:MAX_CANDIDATAS] if analise else ()):
        if linha_da_candidata(i).collidepoint(rato):
            return getattr(avaliada.jogada, "casa", None)
    return None


def desenhar(ecra: pygame.Surface, sessao: Sessao, rato) -> None:
    tema.moldura(ecra, RAIO_X, _titulo(sessao))
    jogada = sessao.vista
    if jogada is None:
        quem = "Ainda ninguém jogou." if sessao.demo else "O rival ainda não jogou."
        tema.escrever(ecra, quem, (RAIO_X.x + 14, RAIO_X.y + 38), 14, tema.TEXTO_FRACO)
        return
    registo = jogada.registo
    _jogada(ecra, sessao, jogada, rato)
    y = RAIO_X.y + 60
    _passo(ecra, "Problema", problema(registo), y)
    if registo.parecer:
        _botao(ecra, PORQUE, "Porquê?", True, rato)
    _passo(ecra, "Sítios", sitios(registo), y + 37)
    _comparacao(ecra, registo, rato)
    _passo(ecra, "Estrada", [estrada(registo)], RAIO_X.bottom - 23)
