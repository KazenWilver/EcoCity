"""Menu de construção e linha de mensagem."""

import pygame

from ecocity.interface import sprites, tema, tinta
from ecocity.interface.disposicao import MENSAGEM, Disposicao
from ecocity.interface.sessao import DEMOLIR, KIANDA, PLANEAR, POUPAR, Sessao
from ecocity.nucleo.mapa import Casa


def _rotulo(sessao: Sessao, escolha: str) -> tuple[str, str]:
    if escolha == DEMOLIR:
        return "Demolir", "grátis"
    if escolha == POUPAR:
        return "Poupar", "passar"
    if escolha == PLANEAR:
        return "Onde construir?", "F3"
    if escolha == KIANDA:
        return "Kianda", "F4"
    tipo = sessao.regras.edificios[escolha]
    return tipo.nome, f"{tipo.custo}"


def desenhar(ecra: pygame.Surface, disposicao: Disposicao, sessao: Sessao, rato) -> None:
    for escolha, rect in disposicao.botoes.items():
        activo = sessao.disponivel(escolha)
        kianda = sessao.conversa and not sessao.conversa.do_rival
        aberto = {PLANEAR: sessao.planeamento, KIANDA: kianda}.get(escolha)
        escolhido = sessao.escolha == escolha or bool(aberto)
        pedido = activo and sessao.guia_a_vista and sessao.guia.passo.botao == escolha
        realce = escolhido or (activo and rect.collidepoint(rato))
        tinta.vidro(ecra, tema.VIDRO_CLARO if realce else tema.VIDRO, rect, 10)
        contorno = tema.DESTAQUE if escolhido else tema.CONTORNO
        tinta.rect(ecra, contorno, rect, 3 if escolhido else 1, border_radius=10)

        if pedido:  # o guia diz para carregar aqui
            tinta.rect(ecra, tema.DESTAQUE, rect.inflate(6, 6), 3, border_radius=10)
            x, y = rect.midtop
            tinta.polygon(ecra, tema.DESTAQUE, [(x - 7, y - 10), (x + 7, y - 10), (x, y - 3)])
        imagem = sprites.icone(escolha, tinta.px(56), 255 if activo else 80)
        tinta.blit(ecra, imagem, True, midtop=(rect.centerx, rect.y - 4))
        nome, custo = _rotulo(sessao, escolha)
        cor = tema.TEXTO if activo else tema.TEXTO_FRACO
        linhas = tema.partir(nome, rect.w - 6, 13)
        y = rect.y + (49 if len(linhas) > 1 else 57)
        for linha in linhas:
            tema.escrever(ecra, linha, (rect.centerx, y), 13, cor, ancora="midtop")
            y += 16
        cor = tema.DESTAQUE if activo else tema.TEXTO_FRACO
        base = (rect.centerx, rect.bottom - 6)
        tema.escrever(ecra, custo, base, 14, cor, True, "midbottom")
        if escolha == KIANDA and sessao.parecer.urgentes:
            centro = (rect.right - 14, rect.y + 14)
            tinta.circle(ecra, tema.RECUSA, centro, 10)
            quantos = str(sessao.parecer.urgentes)
            tema.escrever(ecra, quantos, centro, 14, tema.FUNDO, True, "center")


def mensagem(ecra: pygame.Surface, sessao: Sessao) -> None:
    cor = tema.TEXTO
    if sessao.aviso:
        cor = tema.RECUSA
    elif sessao.novidade and sessao.novidade in sessao.mensagem:
        cor = tema.DESTAQUE
    if sessao.a_rever:
        cor = tema.DESTAQUE
    largura = tema.medir(sessao.mensagem, 17, True) + 28
    fundo = pygame.Rect(MENSAGEM.x, MENSAGEM.y, largura, MENSAGEM.h)
    tinta.vidro(ecra, tema.VIDRO, fundo, 10, tema.BORDA)
    posicao = (MENSAGEM.x + 14, MENSAGEM.centery)
    tema.escrever(ecra, sessao.mensagem, posicao, 17, cor, True, "midleft")


def dica_edificio(sessao: Sessao, escolha: str) -> list[str]:
    """Linhas da caixa que aparece com o rato sobre um botão."""
    if escolha == DEMOLIR:
        return ["Demolir", "Retira um edifício teu.", "Não devolve dinheiro."]
    if escolha == POUPAR:
        return ["Poupar", "Passas a vez sem gastar."]
    if escolha == PLANEAR:
        maximo = sessao.regras["csp"]["max_edificios"]
        return ["Onde construir?", f"Escolhe até {maximo} edifícios.", "Vês onde cabem todos."]
    if escolha == KIANDA:
        linhas = ["Kianda, a conselheira", "Diz o que está mal e porquê."]
        if urgentes := sessao.parecer.urgentes:
            linhas.append(f"Há {urgentes} coisa{'s' if urgentes > 1 else ''} a pedir urgência.")
        return linhas
    tipo = sessao.regras.edificios[escolha]
    linhas = [tipo.nome]
    for valor, texto in (
        (tipo.moradores, "moradores"),
        (tipo.empregos, "empregos"),
        (tipo.energia, "energia"),
        (tipo.agua, "água"),
        (tipo.poluicao, "poluição"),
    ):
        if valor:
            linhas.append(f"{tema.com_sinal(valor)} {texto}")
    linhas.append(f"Manutenção: {tipo.manutencao} por turno")
    if sessao.saida:
        linhas.append("Não há casas livres na tua rua.")
    alcance = sessao.regras["distancias"].get("verde" if escolha == "parque" else escolha)
    if alcance:
        linhas.append(f"Serve habitações até {alcance} casas")
    if escolha == "parque":
        linhas.append("Numa margem, também limpa o rio")
    return linhas


def dica_no_mapa(sessao: Sessao, casa: Casa) -> list[str]:
    """Como no menu. Numa habitação, diz também quantas pessoas lá vivem."""
    linhas = dica_edificio(sessao, sessao.estado_visto.edificios[casa].tipo)
    if sessao.a_rever:
        return linhas
    if moradores := sessao.moradores_de(casa):
        linhas.append(f"Vivem aqui {len(moradores)}. Clica para ver a ficha")
    elif sessao.regras.edificios[sessao.estado.edificios[casa].tipo].moradores:
        linhas.append("Ainda ninguém vive aqui")
    return linhas


def dica(
    ecra: pygame.Surface,
    linhas: list[str],
    rato,
    recusa: bool = False,
    por_cima_de: pygame.Rect | None = None,
) -> None:
    """Caixa junto ao rato, ou por cima de um botão, sempre dentro da janela."""
    largura = max(tema.medir(t, 14, i == 0) for i, t in enumerate(linhas)) + 20
    caixa = pygame.Rect(rato[0] + 16, rato[1] - 14, largura, 20 * len(linhas) + 12)
    janela = pygame.Rect((0, 0), tinta.logico(ecra.get_size()))
    if caixa.right > janela.right:
        caixa.right = rato[0] - 12
    if por_cima_de:
        caixa.midbottom = (por_cima_de.centerx, por_cima_de.y - 6)
    caixa.clamp_ip(janela.inflate(-8, -8))
    tinta.rect(ecra, tema.FUNDO, caixa, border_radius=6)
    tinta.rect(ecra, tema.RECUSA if recusa else tema.CONTORNO, caixa, 1, border_radius=6)
    for i, linha in enumerate(linhas):
        cor = tema.TEXTO if i == 0 else tema.TEXTO_FRACO
        tema.escrever(ecra, linha, (caixa.x + 10, caixa.y + 6 + 20 * i), 14, cor, i == 0)
