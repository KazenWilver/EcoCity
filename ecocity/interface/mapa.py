"""Desenha o mapa, os edifícios e a pré-visualização da jogada."""

import pygame

from ecocity.interface import icones, tema
from ecocity.interface.disposicao import EVENTO, MAPA, Disposicao
from ecocity.interface.passeio import Passeio
from ecocity.interface.sessao import DEMOLIR, HUMANO, Nomes, Quem, Sessao
from ecocity.nucleo.estado import Estado
from ecocity.nucleo.mapa import Casa, Zona

SOMBRA = (12, 26, 30, 120)
FIGURA = 24  # lado da figura de um cidadão, em pontos


def _cor_zona(zona: Zona, rio: float) -> tuple:
    if zona is Zona.RIO:
        return tema.misturar(tema.RIO_MORTO, tema.RIO_LIMPO, rio / 100)
    if zona is Zona.MARGEM:
        return tema.AREIA
    return tema.TERRA[0 if zona is Zona.DISTRITO_1 else 1]


def _legendas(ecra: pygame.Surface, disposicao: Disposicao, nomes: Nomes) -> None:
    mapa, lado = disposicao.mapa, disposicao.lado
    meio = MAPA.x + mapa.colunas * lado // 2
    distrito = mapa.colunas_distrito * lado
    fim = MAPA.x + mapa.colunas * lado
    for texto, x, cor in (
        (nomes.distritos[0], MAPA.x + distrito // 2, tema.JOGADORES[0]),
        ("Rio e margens dos dois", meio, tema.TEXTO_FRACO),
        (nomes.distritos[1], fim - distrito // 2, tema.JOGADORES[1]),
    ):
        tema.escrever(ecra, texto, (x, MAPA.y - 4), 14, cor, True, "midbottom")


def _eventos(ecra: pygame.Surface, avisos: list[str]) -> None:
    """Uma faixa por cima do mapa, no lugar das legendas."""
    pygame.draw.rect(ecra, tema.DESTAQUE, EVENTO, border_radius=5)
    centro = (EVENTO.x + 13, EVENTO.centery)
    pygame.draw.circle(ecra, tema.FUNDO, centro, 8)
    tema.escrever(ecra, "!", centro, 13, tema.DESTAQUE, True, "center")
    texto = "  ·  ".join(avisos)
    posicao = (EVENTO.x + 28, EVENTO.centery)
    tema.escrever(ecra, texto, posicao, 13, tema.FUNDO, True, "midleft")


def _letra(ecra: pygame.Surface, rect: pygame.Rect, letra: str) -> None:
    """Num canto da casa, para não tapar o desenho."""
    tema.escrever(
        ecra, letra, (rect.right - 4, rect.bottom - 2), 13, tema.TEXTO, True, "bottomright"
    )


def _estrada(ecra: pygame.Surface, disposicao: Disposicao, casa: Casa, ligadas, cor) -> None:
    """Quadrado de rua, com um braço até cada casa vizinha que esteja em ``ligadas``."""
    rect = disposicao.rect_casa(casa)
    miolo = rect.inflate(-14, -14)
    pygame.draw.rect(ecra, cor, miolo)
    for vizinha in disposicao.mapa.vizinhas(casa):
        if vizinha in ligadas:
            outro = disposicao.rect_casa(vizinha).inflate(-14, -14)
            pygame.draw.rect(ecra, cor, miolo.union(outro).clip(rect))


def _terreno(ecra: pygame.Surface, disposicao: Disposicao, estado: Estado) -> None:
    mapa = disposicao.mapa
    for x in range(mapa.colunas):
        for y in range(mapa.linhas):
            cor = _cor_zona(mapa.zona((x, y)), estado.rio)
            rect = disposicao.rect_casa((x, y))
            ecra.fill(cor, rect)
            if mapa.zona((x, y)) is not Zona.RIO:
                pygame.draw.rect(ecra, tema.misturar(cor, (0, 0, 0), 0.08), rect, 1)
    ligadas = estado.estradas.union(estado.edificios)
    for casa in estado.estradas:
        ponte = mapa.zona(casa) is Zona.RIO
        cor = tema.PONTE if ponte else tema.ESTRADA
        _estrada(ecra, disposicao, casa, ligadas, cor)
    for casa, edificio in estado.edificios.items():
        imagem = icones.edificio(edificio.tipo, edificio.dono, disposicao.lado)
        ecra.blit(imagem, disposicao.rect_casa(casa))


def _destacar_legais(ecra: pygame.Surface, disposicao: Disposicao, sessao: Sessao) -> None:
    """Escurece as casas onde a escolha actual não é permitida."""
    legais = sessao.casas_legais[sessao.escolha]
    sombra = pygame.Surface((disposicao.lado, disposicao.lado), pygame.SRCALPHA)
    sombra.fill(SOMBRA)
    for x in range(disposicao.mapa.colunas):
        for y in range(disposicao.mapa.linhas):
            if (x, y) not in legais:
                ecra.blit(sombra, disposicao.rect_casa((x, y)))


def _pesquisa(ecra: pygame.Surface, disposicao: Disposicao, sessao: Sessao, casa: Casa) -> None:
    """Numera as casas exploradas pela ordem em que saíram da fronteira."""
    em_uso = next((m for m in sessao.comparar_algoritmos(casa) if m.em_uso), None)
    if em_uso is None:
        return
    explorados, caminho = em_uso.pesquisa.explorados, em_uso.pesquisa.caminho
    for i, no in enumerate(explorados):
        parte = i / max(1, len(explorados) - 1)
        cor = tema.misturar(*tema.EXPLORADA, parte)
        rect = disposicao.rect_casa(no).inflate(-4, -4)
        pygame.draw.rect(ecra, cor, rect, border_radius=6)
        letra = tema.FUNDO if parte < 0.5 else tema.TEXTO
        tema.escrever(ecra, str(i + 1), (rect.x + 2, rect.y + 1), 12, letra, True)
    centros = [disposicao.rect_casa(no).center for no in caminho]
    if len(centros) > 1:
        pygame.draw.lines(ecra, tema.FUNDO, False, centros, 6)
        pygame.draw.lines(ecra, tema.DESTAQUE, False, centros, 3)


def _plano(ecra: pygame.Surface, disposicao: Disposicao, sessao: Sessao) -> None:
    """Casas riscadas do edifício em foco e o lugar de cada edifício do plano."""
    plano = sessao.planeamento
    veu = pygame.Surface((disposicao.lado, disposicao.lado), pygame.SRCALPHA)
    for casa, motivo in plano.motivos.items():
        if casa not in plano.casas:
            cor = tema.RESTRICOES.get(motivo)
            veu.fill((*cor, 150) if cor else SOMBRA)
            ecra.blit(veu, disposicao.rect_casa(casa))
            _letra(ecra, disposicao.rect_casa(casa), tema.LETRAS_DAS_RESTRICOES.get(motivo, ""))
    ruas = plano.proposta.plano.ruas
    novas = {rua for casa in plano.casas for rua in ruas[casa]}
    ligadas = sessao.estado.estradas.union(novas, plano.casas)
    for rua in novas:
        _estrada(ecra, disposicao, rua, ligadas, tema.DESTAQUE)
    for i, (tipo, casa) in enumerate(zip(plano.tipos, plano.casas, strict=False)):
        rect = disposicao.rect_casa(casa)
        ecra.blit(icones.edificio(tipo, HUMANO, disposicao.lado, 215), rect)
        cor = tema.DESTAQUE if i == plano.foco else tema.TEXTO
        pygame.draw.rect(ecra, cor, rect, 3, border_radius=4)
        pygame.draw.circle(ecra, tema.FUNDO, (rect.x + 8, rect.y + 8), 9)
        tema.escrever(ecra, str(i + 1), (rect.x + 8, rect.y + 8), 13, cor, True, "center")


def _previsao(ecra: pygame.Surface, disposicao: Disposicao, sessao: Sessao, casa: Casa) -> None:
    previsao = sessao.prever(casa)
    rect = disposicao.rect_casa(casa)
    if not previsao.legal:
        pygame.draw.rect(ecra, tema.RECUSA, rect, 3, border_radius=4)
        return
    ruas = sessao.estado.estradas.union(previsao.estrada, [casa])
    for passo in previsao.estrada:
        _estrada(ecra, disposicao, passo, ruas, tema.DESTAQUE)
    if sessao.escolha != DEMOLIR:
        ecra.blit(icones.edificio(sessao.escolha, HUMANO, disposicao.lado, 200), rect)
    pygame.draw.rect(ecra, tema.DESTAQUE, rect, 3, border_radius=4)


def _ponto_da_figura(disposicao: Disposicao, quem: Quem, posicao) -> tuple[int, int]:
    """Afasta um pouco cada cidadão do meio da rua, para não se taparem todos."""
    x, y = disposicao.ponto(posicao)
    return x + (quem.numero * 5) % 13 - 6, y + (quem.numero * 7) % 11 - 5


def cidadao_em(disposicao: Disposicao, passeio: Passeio, rato) -> Quem | None:
    """O cidadão que anda na rua por baixo do rato."""
    for quem, posicao in passeio.posicoes().items():
        x, y = _ponto_da_figura(disposicao, quem, posicao)
        if abs(rato[0] - x) <= FIGURA // 2 and abs(rato[1] - y) <= FIGURA // 2:
            return quem
    return None


def _caminho_seguido(ecra: pygame.Surface, disposicao: Disposicao, sessao: Sessao) -> None:
    ficha = sessao.ficha()
    if ficha is None:
        return
    habitacao = disposicao.rect_casa(ficha.cidadao.habitacao)
    pygame.draw.rect(ecra, tema.DESTAQUE, habitacao, 3, border_radius=8)
    destino = ficha.decisao.escolhida.destino
    if destino:
        centros = [disposicao.ponto(casa) for casa in destino.caminho]
        pygame.draw.lines(ecra, tema.FUNDO, False, centros, 6)
        pygame.draw.lines(ecra, tema.DESTAQUE, False, centros, 3)
        rect = disposicao.rect_casa(destino.casa)
        pygame.draw.rect(ecra, tema.DESTAQUE, rect, 3, border_radius=8)


def _explicacao(ecra: pygame.Surface, disposicao: Disposicao, sessao: Sessao) -> None:
    """Realça as casas de que a explicação fala. A vermelho, as que poluem."""
    estado = sessao.conversa.parecer.estado
    for casa in sessao.conversa.casas:
        polui = estado.regras.edificios[estado.edificios[casa].tipo].poluicao > 0
        cor = tema.RESTRICOES["poluicao"] if polui else tema.DESTAQUE
        rect = disposicao.rect_casa(casa)
        pygame.draw.rect(ecra, tema.FUNDO, rect.inflate(4, 4), 6, border_radius=9)
        pygame.draw.rect(ecra, cor, rect.inflate(2, 2), 4, border_radius=8)
        if polui:
            canto = pygame.Rect(rect.x, rect.y, 16, 16)
            pygame.draw.rect(ecra, cor, canto, border_radius=4)
            tema.escrever(ecra, "P", canto.center, 13, tema.TEXTO, True, "center")


def _cidadaos(
    ecra: pygame.Surface, disposicao: Disposicao, sessao: Sessao, passeio: Passeio
) -> None:
    for quem, posicao in passeio.posicoes().items():
        ponto = _ponto_da_figura(disposicao, quem, posicao)
        if quem == sessao.seguido:
            pygame.draw.circle(ecra, tema.DESTAQUE, ponto, FIGURA // 2 + 3)
        imagem = icones.icone(sessao.cidadao(quem).perfil, FIGURA)
        ecra.blit(imagem, imagem.get_rect(center=ponto))


def _plano_do_agente(ecra: pygame.Surface, disposicao: Disposicao, sessao: Sessao) -> None:
    """Ao rever uma decisão, numera as casas que o CSP deu a cada edifício do plano."""
    registo = sessao.vista.registo
    if registo.plano is None:
        return
    pares = zip(registo.plano.tipos, registo.plano.casas, strict=True)
    for i, (tipo, casa) in enumerate(pares, 1):
        rect = disposicao.rect_casa(casa)
        imagem = icones.edificio(tipo, registo.estado.jogador, disposicao.lado, 120)
        ecra.blit(imagem, rect)
        pygame.draw.circle(ecra, tema.FUNDO, (rect.x + 8, rect.y + 8), 9)
        centro = (rect.x + 8, rect.y + 8)
        tema.escrever(ecra, str(i), centro, 13, tema.TEXTO, True, "center")


def desenhar(
    ecra: pygame.Surface,
    disposicao: Disposicao,
    sessao: Sessao,
    passeio: Passeio,
    casa: Casa | None,
    candidata: Casa | None = None,
) -> None:
    """``casa`` é a que está por baixo do rato; ``candidata``, a do Raio-X, se houver."""
    if avisos := sessao.avisos_de_eventos:
        _eventos(ecra, avisos)
    else:
        _legendas(ecra, disposicao, sessao.nomes)
    _terreno(ecra, disposicao, sessao.estado_visto)
    if sessao.a_rever and not sessao.conversa:
        _plano_do_agente(ecra, disposicao, sessao)
    if sessao.vista and sessao.vista.casa:
        rect = disposicao.rect_casa(sessao.vista.casa)
        pygame.draw.rect(ecra, tema.TEXTO, rect, 3, border_radius=8)
    if candidata:
        rect = disposicao.rect_casa(candidata)
        pygame.draw.rect(ecra, tema.FUNDO, rect.inflate(4, 4), 6, border_radius=9)
        pygame.draw.rect(ecra, tema.DESTAQUE, rect.inflate(2, 2), 4, border_radius=8)
    if not sessao.a_rever:
        _caminho_seguido(ecra, disposicao, sessao)
        _cidadaos(ecra, disposicao, sessao, passeio)
    if sessao.planeamento:
        _plano(ecra, disposicao, sessao)
    if sessao.conversa:
        _explicacao(ecra, disposicao, sessao)
    if sessao.escolha:
        _destacar_legais(ecra, disposicao, sessao)
    if casa and sessao.escolha and not sessao.ver_pesquisa:
        _previsao(ecra, disposicao, sessao, casa)
    if casa and sessao.ver_pesquisa:
        _pesquisa(ecra, disposicao, sessao, casa)
