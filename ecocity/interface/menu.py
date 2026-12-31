"""Menu de construção e linha de mensagem."""

import pygame

from ecocity.interface import icones, tema
from ecocity.interface.disposicao import MENSAGEM, Disposicao
from ecocity.interface.sessao import DEMOLIR, KIANDA, PLANEAR, POUPAR, Sessao
from ecocity.nucleo.mapa import Casa


def _rotulo(sessao: Sessao, escolha: str) -> tuple[str, str]:
    if escolha == DEMOLIR:
        return "Demolir", "grátis"
    if escolha == POUPAR:
        return "Poupar", "passa a vez"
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
        pygame.draw.rect(ecra, tema.PAINEL_CLARO if realce else tema.PAINEL, rect, border_radius=8)
        contorno = tema.DESTAQUE if escolhido else tema.CONTORNO
        pygame.draw.rect(ecra, contorno, rect, 3 if escolhido else 1, border_radius=8)

        if pedido:  # o guia diz para carregar aqui
            pygame.draw.rect(ecra, tema.DESTAQUE, rect.inflate(6, 6), 3, border_radius=10)
            x, y = rect.midtop
            pygame.draw.polygon(ecra, tema.DESTAQUE, [(x - 7, y - 10), (x + 7, y - 10), (x, y - 3)])
        imagem = icones.icone(escolha, 40, 255 if activo else 90)
        ecra.blit(imagem, imagem.get_rect(midtop=(rect.centerx, rect.y + 6)))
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
            pygame.draw.circle(ecra, tema.RECUSA, centro, 10)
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
    posicao = (MENSAGEM.x, MENSAGEM.centery)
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
    largura = max(tema.letra(14, i == 0).size(t)[0] for i, t in enumerate(linhas)) + 20
    caixa = pygame.Rect(rato[0] + 16, rato[1] - 14, largura, 20 * len(linhas) + 12)
    if caixa.right > ecra.get_width():
        caixa.right = rato[0] - 12
    if por_cima_de:
        caixa.midbottom = (por_cima_de.centerx, por_cima_de.y - 6)
    caixa.clamp_ip(ecra.get_rect().inflate(-8, -8))
    pygame.draw.rect(ecra, tema.FUNDO, caixa, border_radius=6)
    pygame.draw.rect(ecra, tema.RECUSA if recusa else tema.CONTORNO, caixa, 1, border_radius=6)
    for i, linha in enumerate(linhas):
        cor = tema.TEXTO if i == 0 else tema.TEXTO_FRACO
        tema.escrever(ecra, linha, (caixa.x + 10, caixa.y + 6 + 20 * i), 14, cor, i == 0)
