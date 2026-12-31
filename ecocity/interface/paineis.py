"""Barra do topo, painel dos seis indicadores e o que ocupa o painel de baixo."""

from dataclasses import astuple

import pygame

from ecocity.agentes.cidadao import Opcao
from ecocity.interface import calor, conselheiro, estilo, movimento, raio_x, sprites, tema, tinta
from ecocity.interface.conselheiros import actual
from ecocity.interface.disposicao import (
    AJUDA,
    ESTILO,
    FECHAR_GUIA,
    INDICADORES,
    INICIO,
    PESQUISA,
    RAIO_X,
    TOPO,
    linha_do_indicador,
    linha_do_plano,
)
from ecocity.interface.fichas import HUMANO, RIVAL, Ficha
from ecocity.interface.guia import PASSOS
from ecocity.interface.nomes import AREAS
from ecocity.interface.planeamento import Planeamento
from ecocity.interface.sessao import Sessao
from ecocity.nucleo.ambiente import rio_seguinte
from ecocity.nucleo.mapa import Casa
from ecocity.nucleo.niveis import PIOR
from ecocity.nucleo.regras import DESEJOS, EMPREGO

NOMES_DESEJOS = {
    "trajecto": "Trajecto",
    "emprego": "Emprego",
    "ar_verde": "Ar e verde",
    "servicos": "Serviços",
    "agua_luz": "Água e luz",
}
VERBOS = {
    "escola": "Estudar",
    "clinica": "Ir à clínica",
    "comercio": "Ir às compras",
    "parque": "Ir ao parque",
}
# O edifício que mais ajuda cada indicador faz de ícone.
ICONES = {
    "habitacao": "habitacao",
    "transportes": "paragem",
    "agua": "eta",
    "energia": "parque_solar",
    "espacos_verdes": "parque",
    "qualidade_vida": "clinica",
}
MAX_OPCOES = 5  # as que cabem na ficha
MAX_RELAXAR = 2  # os conselhos que cabem no plano

AJUDAS_CSP = {"mrv": "MRV", "forward_checking": "FC", "ac3": "AC-3"}
NOMES_RESTRICOES = {
    "poluicao": "Poluição",
    "servico": "Serviço",
    "agua": "Água",
    "espaco": "Espaço",
    "orcamento": "Dinheiro",
}


def _barra(ecra: pygame.Surface, rect: pygame.Rect, valor: float, cor: tuple, chave="") -> None:
    """Com uma ``chave``, a barra caminha até ao valor novo."""
    tema.barra(ecra, rect, valor, cor, movimento.suave(chave, valor) if chave else None)


def _cidade(ecra: pygame.Surface, sessao: Sessao, jogador: int, x: int) -> None:
    cidade, resumo = sessao.estado.cidades[jogador], sessao.resumos[jogador]
    nome = sessao.nomes.titulos[jogador]
    fim = tema.escrever(ecra, nome, (x, 7), 14, tema.JOGADORES[jogador], True).right
    ids = f"IDS {tema.numero(movimento.suave(f'ids {jogador}', resumo.ids))}"
    tema.escrever(ecra, ids, (fim + 10, 7), 14, tema.TEXTO, True)
    negativos = cidade.turnos_negativos
    if negativos:
        limite = sessao.regras["economia"]["turnos_falencia"]
        texto, cor = f"falência: {negativos} de {limite}", tema.RECUSA
    else:
        texto = f"{tema.com_sinal(resumo.receita)} por turno"
        cor = tema.TEXTO_FRACO if resumo.receita >= 0 else tema.RECUSA
    tema.moeda(ecra, (x + 8, 36), 9)
    saldo = f"{movimento.suave(f'saldo {jogador}', cidade.saldo):.0f}".replace("-", "−")
    vivo = tema.RECUSA if negativos else tema.DESTAQUE
    fim = tema.escrever(ecra, saldo, (x + 22, 36), 19, vivo, True, "midleft").right
    tema.escrever(ecra, texto, (fim + 8, 37), 13, cor, ancora="midleft")


def topo(ecra: pygame.Surface, sessao: Sessao, rato) -> None:
    tinta.degrade(ecra, tema.VIDRO_CIMA, tema.VIDRO, TOPO)
    tinta.rect(ecra, tema.DESTAQUE, (0, TOPO.bottom - 2, TOPO.w, 2))
    estado = sessao.estado
    tema.escrever(ecra, "EcoCity", (16, TOPO.centery), 24, tema.DESTAQUE, True, "midleft")
    turno = f"Turno {estado.turno} de {sessao.regras.turnos}"
    if sessao.nivel:
        tema.escrever(ecra, turno, (136, 7), 16, negrito=True)
        nome = sessao.nivel.nome
        tema.escrever(ecra, nome, (136, 28), 14, tema.TEXTO_FRACO)
    else:
        tema.escrever(ecra, turno, (136, TOPO.centery), 18, negrito=True, ancora="midleft")
    _cidade(ecra, sessao, HUMANO, 300)
    _cidade(ecra, sessao, RIVAL, 580)

    tema.escrever(ecra, "Saúde do rio", (860, 7), 14, tema.RIO_TEXTO, True)
    cor = tema.misturar(tema.RIO_MORTO, tema.RIO_LIMPO, estado.rio / 100)
    _barra(ecra, pygame.Rect(860, 29, 118, 14), estado.rio, cor, "rio")
    variacao = round(rio_seguinte(estado) - estado.rio, 1)
    texto = tema.numero(estado.rio)
    if variacao:
        texto += f" ({tema.com_sinal(variacao)})"
    cor = tema.RECUSA if variacao < 0 else tema.TEXTO
    tema.escrever(ecra, texto, (986, 36), 15, cor, ancora="midleft")

    for rect, texto in ((INICIO, "Menu"), (AJUDA, "Ajuda")):
        cor = tema.botao(ecra, rect, rect.collidepoint(rato))
        tema.escrever(ecra, texto, rect.center, 15, cor, True, "center")


def _contas(sessao: Sessao) -> tuple[str, ...]:
    """O porquê de cada nota da cidade 1, em poucas palavras."""
    resumo = sessao.resumos[HUMANO]
    b = resumo.balanco
    if not b.moradores:
        return ("sem moradores ainda",) + ("",) * 5
    limpa = 100 * b.energia_renovavel / b.energia_oferta if b.energia_oferta else 0
    return (
        f"{b.lugares} lugares para {b.procura_habitacao}",
        f"{resumo.empregados} de {resumo.procuram_emprego} com emprego",
        f"produz {b.agua_oferta:.0f}, gasta {b.agua_procura}",
        f"produz {b.energia_oferta:.0f}, gasta {b.energia_procura}, {limpa:.0f} % limpa",
        "ar limpo e parques perto",
        f"{b.moradores} moradores, {resumo.sairam} já saíram",
    )


def _botao_estilo(ecra: pygame.Surface, sessao: Sessao, rato) -> None:
    if sessao.demo:
        return
    tema.botao(ecra, ESTILO, ESTILO.collidepoint(rato), raio=6)
    texto = "F5: a tua carta" if sessao.estudo else "F5: o teu estilo e a missão"
    tema.escrever(ecra, texto, ESTILO.center, 13, negrito=True, ancora="center")


def _objectivo(ecra: pygame.Surface, sessao: Sessao) -> None:
    """O que o nível pede, com um visto em cada parte já cumprida."""
    x, y = INDICADORES.x + 14, INDICADORES.y + 17
    for meta in sessao.objectivo:
        tema.visto(ecra, (x + 6, y), meta.cumprida, 7)
        cor = tema.TEXTO if meta.cumprida else tema.DESTAQUE
        rect = tema.escrever(ecra, meta.texto, (x + 17, y), 14, cor, True, "midleft")
        x = rect.right + 10
    fim = (INDICADORES.right - 132, INDICADORES.y + 26)
    tema.escrever(ecra, "IDS", fim, 14, tema.TEXTO_FRACO, True, "topright")


def indicadores(ecra: pygame.Surface, sessao: Sessao, rato) -> None:
    area = INDICADORES
    objectivo = sessao.objectivo
    tema.moldura(ecra, area, "" if objectivo else "Índice de Desenvolvimento (IDS)")
    if objectivo:
        _objectivo(ecra, sessao)
    _botao_estilo(ecra, sessao, rato)
    missao = sessao.acompanhamento.missao if sessao.acompanhamento else None
    minimos = {meta.area: meta.minimo for meta in objectivo}
    if PIOR in minimos:
        minimos = dict.fromkeys(AREAS, minimos[PIOR])
    colunas = (area.right - 78, area.right - 14)
    for x, jogador, nome in zip(colunas, (HUMANO, RIVAL), sessao.nomes.curtos, strict=True):
        cor = tema.JOGADORES[jogador]
        tema.escrever(ecra, nome, (x, area.y + 8), 13, cor, True, "topright")
        ids = tema.numero(movimento.suave(f"ids {jogador}", sessao.resumos[jogador].ids))
        tema.escrever(ecra, ids, (x, area.y + 23), 19, tema.TEXTO, True, "topright")

    notas = [astuple(resumo.indicadores) for resumo in sessao.resumos]
    pior = min(notas[HUMANO])
    linhas = zip(AREAS.items(), _contas(sessao), *notas, strict=True)
    for i, ((id_, nome), conta, minha, dele) in enumerate(linhas):
        y = area.y + 54 + 33 * i
        qual = calor.DO_INDICADOR.get(id_)
        if qual and (qual == sessao.mapa_de_calor or linha_do_indicador(i).collidepoint(rato)):
            tema.botao(ecra, linha_do_indicador(i), raio=8)
        fraco = minha == pior and sessao.resumos[HUMANO].ids > 0
        cor = tema.DESTAQUE if fraco else tema.TEXTO
        imagem = sprites.icone(ICONES[id_], tinta.px(30))
        tinta.blit(ecra, imagem, True, center=(area.x + 24, y + 9))
        tema.escrever(ecra, nome, (area.x + 42, y - 2), 14, cor, True)
        em_missao = missao is not None and missao.area == id_
        if em_missao:
            conta = f"missão: {missao.alvo} até ao turno {missao.prazo}"
        letra = tema.DESTAQUE if em_missao else tema.TEXTO_FRACO
        tema.escrever(ecra, conta, (area.x + 42, y + 14), 12, letra)
        barra = pygame.Rect(area.x + 226, y + 1, 96, 11)
        _barra(ecra, barra, minha, tema.JOGADORES[HUMANO], f"{id_} 0")
        _barra(ecra, barra.move(0, 14), dele, tema.JOGADORES[RIVAL], f"{id_} 1")
        if id_ in minimos:
            alvo = barra.x + round(barra.w * minimos[id_] / 100)
            tinta.line(ecra, tema.TEXTO, (alvo, barra.y - 3), (alvo, barra.bottom + 2), 2)
        if em_missao:
            alvo = barra.x + round(barra.w * missao.alvo / 100)
            tinta.line(ecra, tema.DESTAQUE, (alvo, barra.y - 3), (alvo, barra.bottom + 2), 2)
        for x, nota in zip(colunas, (minha, dele), strict=True):
            tema.escrever(ecra, f"{nota:.0f}", (x, y + 12), 16, cor, ancora="midright")
            cor = tema.TEXTO


def _guia(ecra: pygame.Surface, sessao: Sessao, rato) -> None:
    """O passo actual do tutorial, no lugar do Raio-X."""
    guia, area = sessao.guia, RAIO_X
    tema.moldura(ecra, area, f"Guia: passo {guia.i + 1} de {len(PASSOS)}")
    x, y = area.x + 14, area.y + 46
    tema.escrever(ecra, guia.passo.titulo, (x, y), 22, tema.DESTAQUE, True)
    y += 38
    quem = actual().com_artigo
    texto = guia.passo.texto.replace("{Quem}", quem[0].upper() + quem[1:])
    for linha in tema.partir(texto, area.w - 28, 17):
        tema.escrever(ecra, linha, (x, y), 17)
        y += 25
    for i in range(len(PASSOS)):
        centro = (x + 8 + 22 * i, FECHAR_GUIA.centery)
        if i < guia.i:
            tema.visto(ecra, centro, True)
        else:
            tinta.circle(ecra, tema.TEXTO, centro, 7, 0 if i == guia.i else 2)
    tema.botao(ecra, FECHAR_GUIA, FECHAR_GUIA.collidepoint(rato))
    tema.escrever(ecra, "Fechar guia", FECHAR_GUIA.center, 13, negrito=True, ancora="center")


def _pesquisa(ecra: pygame.Surface, sessao: Sessao, casa: Casa | None) -> None:
    """Compara os cinco algoritmos na casa por baixo do rato."""
    area = RAIO_X
    tema.moldura(ecra, area, "Pesquisa da estrada")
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
        nome = raio_x.ALGORITMOS[medida.algoritmo] + (" (em uso)" if medida.em_uso else "")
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


TRABALHAR = "Trabalhar: "


def descrever(sessao: Sessao, opcao: Opcao) -> str:
    """O que o cidadão faz, em poucas palavras."""
    if opcao.destino is None:
        return "Ficar em casa"
    if opcao.destino.actividade == EMPREGO:
        tipo = sessao.estado.edificios[opcao.destino.casa].tipo
        return f"{TRABALHAR}{sessao.regras.edificios[tipo].nome}"
    return VERBOS[opcao.destino.actividade]


def _opcoes_da_ficha(ficha: Ficha) -> list[Opcao]:
    """As melhores, por ordem, e sempre a de ficar em casa."""
    casa, *resto = ficha.decisao.opcoes
    # A escolhida vem primeiro, mesmo que outra empate com ela.
    resto.sort(key=lambda o: (-o.utilidade, o is not ficha.decisao.escolhida))
    melhores = sorted([casa, *resto[: MAX_OPCOES - 1]], key=lambda o: -o.utilidade)
    return melhores


def _ficha(ecra: pygame.Surface, sessao: Sessao, ficha: Ficha) -> None:
    """O Raio-X de um cidadão: o que sente, as opções que comparou e a que escolheu."""
    area, cidadao, escolhida = RAIO_X, ficha.cidadao, ficha.decisao.escolhida
    regras = sessao.regras["cidadaos"]
    tema.moldura(ecra, area, "")
    retrato = sprites.icone(ficha.perfil.id, tinta.px(44))
    tinta.blit(ecra, retrato, True, topleft=(area.x + 8, area.y + 3))
    x, y = area.x + 54, area.y + 7
    cor = tema.JOGADORES[ficha.quem.jogador]
    tema.escrever(ecra, f"{ficha.nome}, {ficha.perfil.nome.lower()}", (x, y), 17, cor, True)
    texto = f"Vive na casa {cidadao.habitacao}"
    tema.escrever(ecra, texto, (x, y + 20), 13, tema.TEXTO_FRACO)

    x, y = area.x + 14, area.y + 52
    mal = cidadao.satisfacao < regras["limiar"]
    cor = tema.RECUSA if mal else tema.TEXTO
    texto = f"Satisfação {100 * cidadao.satisfacao:.0f}"
    tema.escrever(ecra, texto, (x, y), 14, cor, True)
    barra = pygame.Rect(x + 108, y + 4, 120, 10)
    _barra(ecra, barra, 100 * cidadao.satisfacao, cor)
    limite = barra.x + round(barra.w * regras["limiar"])
    tinta.line(ecra, tema.DESTAQUE, (limite, barra.y - 3), (limite, barra.bottom + 2), 2)
    texto = f"turnos maus: {cidadao.turnos_mal} de {regras['paciencia']}"
    tema.escrever(ecra, texto, (area.right - 14, y), 13, cor, ancora="topright")

    y = area.y + 82
    colunas = [area.x + dx for dx in (118, 158, 200)]
    tema.escrever(ecra, "Desejo", (x, y), 13, tema.TEXTO_FRACO)
    for coluna, titulo in zip(colunas, ("Nota", "Peso", "Total"), strict=True):
        tema.escrever(ecra, titulo, (coluna, y), 13, tema.TEXTO_FRACO, ancora="topright")
    for i, desejo in enumerate(DESEJOS):
        linha = y + 22 + 22 * i
        nota, peso = 100 * escolhida.notas[desejo], ficha.perfil.pesos[desejo]
        tema.escrever(ecra, NOMES_DESEJOS[desejo], (x, linha), 14)
        valores = (f"{nota:.0f}", f"{100 * peso:.0f} %", f"{nota * peso:.0f}")
        for coluna, valor in zip(colunas, valores, strict=True):
            tema.escrever(ecra, valor, (coluna, linha), 14, ancora="topright")

    x = area.x + 220
    colunas = (area.right - 62, area.right - 14)
    tema.escrever(ecra, "Opção", (x, y), 13, tema.TEXTO_FRACO)
    for coluna, titulo in zip(colunas, ("Custo", "Utilid."), strict=True):
        tema.escrever(ecra, titulo, (coluna, y), 13, tema.TEXTO_FRACO, ancora="topright")
    for i, opcao in enumerate(_opcoes_da_ficha(ficha)):
        linha, eleita = y + 22 + 22 * i, opcao is escolhida
        cor = tema.DESTAQUE if eleita else tema.TEXTO
        # Nesta coluna não cabe "Trabalhar: Estação de água": basta o nome do sítio.
        texto = descrever(sessao, opcao).removeprefix(TRABALHAR)
        tema.escrever(ecra, texto, (x, linha), 13, cor, eleita)
        custo = f"{opcao.destino.custo:g}" if opcao.destino else "0"
        for coluna, valor in zip(colunas, (custo, f"{100 * opcao.utilidade:.0f}"), strict=True):
            tema.escrever(ecra, valor, (coluna, linha), 13, cor, eleita, "topright")

    y = area.y + 218
    texto = f"Escolheu a opção com maior utilidade, entre {len(ficha.decisao.opcoes)}."
    tema.escrever(ecra, texto, (area.x + 14, y), 13)
    texto = "Clica na mesma habitação para ver o morador seguinte."
    tema.escrever(ecra, texto, (area.x + 14, y + 19), 13, tema.TEXTO_FRACO)


def _plano(ecra: pygame.Surface, plano: Planeamento) -> None:
    """O Raio-X do CSP: domínios, solução, trabalho da procura e casas riscadas."""
    area = RAIO_X
    tema.moldura(ecra, area, "Onde construir?")
    x, y = area.x + 14, area.y + 38
    if not plano.tipos:
        texto = (
            f"Escolhe em baixo até {plano.opcoes['max_edificios']} edifícios. O plano procura uma "
            "casa para cada um, de forma a cumprir todas as regras ao mesmo tempo."
        )
        for i, linha in enumerate(tema.partir(texto, area.w - 28, 14)):
            tema.escrever(ecra, linha, (x, y + 20 * i), 14, tema.TEXTO_FRACO)
        return

    csp, resposta = plano.proposta.plano, plano.proposta.resposta
    colunas = [area.x + dx for dx in (290, 352, 418)]
    tema.escrever(ecra, "Edifício", (x, y), 13, tema.TEXTO_FRACO)
    for coluna, titulo in zip(colunas, ("Possíveis", "Casa", "Moedas"), strict=True):
        tema.escrever(ecra, titulo, (coluna, y), 13, tema.TEXTO_FRACO, ancora="topright")
    for i in range(len(plano.tipos)):
        linha, em_foco = linha_do_plano(i), i == plano.foco
        if em_foco:
            tinta.rect(ecra, tema.PAINEL_CLARO, linha, border_radius=5)
        cor = tema.DESTAQUE if em_foco else tema.TEXTO
        tema.escrever(ecra, f"{i + 1}. {plano.nome(i)}", (x, linha.y + 1), 14, cor, em_foco)
        casa = plano.casas[i] if plano.casas else None
        valores = (
            str(len(csp.problema.dominios[i])),
            f"{casa}" if casa else "—",
            str(csp.custos[i][casa]) if casa else "—",
        )
        for coluna, valor in zip(colunas, valores, strict=True):
            tema.escrever(ecra, valor, (coluna, linha.y + 1), 14, cor, em_foco, "topright")

    y = linha_do_plano(len(plano.tipos)).y + 4
    if plano.casas:
        texto = f"Total: {csp.custo(plano.casas)} de {tema.moedas(csp.orcamento)} previstas"
        tema.escrever(ecra, texto, (x, y), 14)
        y += 19
    elif resposta.desistiu:
        tema.escrever(ecra, "Desisti: não sei se há solução.", (x, y), 14, tema.RECUSA, True)
        y += 19
    else:
        conselhos = plano.conselhos()
        texto = "Não há solução. Podes " + "; ou ".join(conselhos[:MAX_RELAXAR]) + "."
        if len(conselhos) > MAX_RELAXAR:
            texto += f" Há mais {len(conselhos) - MAX_RELAXAR} formas."
        if not conselhos:
            texto = "Não há solução, nem a relaxar regras: faltam casas livres."
        for linha in tema.partir(texto, area.w - 28, 13):
            tema.escrever(ecra, linha, (x, y), 13, tema.RECUSA)
            y += 17
    ligadas = [n for a, n in AJUDAS_CSP.items() if plano.opcoes[a]] or ["nenhuma"]
    texto = f"{resposta.nos} nós, {resposta.retrocessos} retrocessos. Ajudas: {', '.join(ligadas)}"
    tema.escrever(ecra, texto, (x, y), 13, tema.TEXTO_FRACO)

    x_cor, y = x, area.bottom - 22
    for familia, quantas in plano.contar_motivos():
        quadrado = pygame.Rect(x_cor, y + 1, 14, 14)
        tinta.rect(ecra, tema.RESTRICOES[familia], quadrado, border_radius=2)
        letra = tema.LETRAS_DAS_RESTRICOES[familia]
        tema.escrever(ecra, letra, quadrado.center, 11, tema.TEXTO, True, "center")
        texto = f"{NOMES_RESTRICOES[familia]} {quantas}"
        rect = tema.escrever(ecra, texto, (x_cor + 18, y), 12)
        x_cor = rect.right + 10


def _botao_pesquisa(ecra: pygame.Surface, sessao: Sessao, rato) -> None:
    if (sessao.demo and sessao.raio_x_a_vista) or sessao.guia_a_vista:
        return
    sobre = PESQUISA.collidepoint(rato)
    tema.botao(ecra, PESQUISA, sobre, raio=6)
    texto = "F2: ver Raio-X" if sessao.ver_pesquisa else "F2: ver pesquisa"
    if sessao.seguido:
        texto = "Esc: fechar ficha"
    elif sessao.planeamento:
        texto = "Esc: fechar plano"
    elif sessao.conversa:
        texto = "Esc: voltar" if sessao.conversa.abertos else "Esc: fechar"
    elif sessao.ver_estilo:
        texto = "F5: ver Raio-X"
    tema.escrever(ecra, texto, PESQUISA.center, 13, negrito=True, ancora="center")


def painel(ecra: pygame.Surface, sessao: Sessao, casa: Casa | None, rato) -> None:
    """Ficha do cidadão, "Onde construir?" (F3), conselhos (F4), estilo (F5), pesquisa (F2)."""
    if ficha := sessao.ficha():
        _ficha(ecra, sessao, ficha)
    elif sessao.planeamento:
        _plano(ecra, sessao.planeamento)
    elif sessao.conversa and sessao.conversa.abertos:
        conselheiro.porque(ecra, sessao.conversa, rato)
    elif sessao.conversa:
        conselheiro.conselhos(ecra, sessao, rato)
    elif sessao.ver_estilo:
        estilo.desenhar(ecra, sessao)
    elif sessao.ver_pesquisa:
        _pesquisa(ecra, sessao, casa)
    elif sessao.guia_a_vista:
        _guia(ecra, sessao, rato)
    else:
        raio_x.desenhar(ecra, sessao, rato)
    _botao_pesquisa(ecra, sessao, rato)
