"""Desenha a cidade: o chão, o que está em pé, por ordem de profundidade, e os avisos."""

from functools import lru_cache

import pygame

from ecocity.interface import calor, movimento, sprites, tema, tempo, tinta
from ecocity.interface.disposicao import EVENTO, MINIMAPA, Disposicao
from ecocity.interface.passeio import Andar, Passeio
from ecocity.interface.sessao import NO_QUE_HA, Quem, Sessao
from ecocity.interface.sprites import PASSOS
from ecocity.interface.terreno import FUNDURA, Terreno, acaso
from ecocity.interface.vida import Vida, e_margem
from ecocity.nucleo.estado import Estado
from ecocity.nucleo.mapa import Casa, Mapa, Zona

VEU = (12, 26, 30, 120)
PODE = (255, 250, 214, 70)
PESSOA = 0.84  # do tamanho da folha: maiores, tapavam as portas
PASSADAS = 14  # imagens da passada por casa andada
SEM_LUZ = (146, 150, 174)
CONTENTES, TRISTES = 0.72, 0.42  # satisfação com que uma casa ganha jardim ou fica ao abandono
ABANDONO = (196, 176, 152)
# Onde ficam as plantas de cada casa: na beira da frente, dos dois lados.
CANTEIROS = ((0.94, 0.16), (0.94, 0.84), (0.16, 0.94), (0.84, 0.94))
JARDIM = ("natureza/flor_1", "natureza/arbusto_1", "natureza/flor_2", "natureza/arbusto_1")
ERVAS = ("natureza/erva_1", "natureza/capim", "natureza/erva_2", "natureza/capim")
SEM_VALOR = (70, 78, 96, 190)  # edifícios de que este mapa não fala
CALOR = ((206, 66, 52), (250, 204, 84), (58, 168, 150))  # de mau a bom

# Uma coisa em pé: a soma da coluna com a linha diz o que fica à frente de quê.
EmPe = tuple[float, sprites.Imagem, tuple[int, int]]


# Formas no chão


def _losango(centro: tuple[int, int], lado: int) -> list[tuple[int, int]]:
    x, y = centro
    return [(x, y - lado // 4), (x + lado // 2, y), (x, y + lado // 4), (x - lado // 2, y)]


@lru_cache(maxsize=128)
def _tapete(lado: int, cor: tuple) -> pygame.Surface:
    """Um losango com transparência, já pronto para colar em muitas casas."""
    imagem = pygame.Surface((lado, lado // 2), pygame.SRCALPHA)
    pygame.draw.polygon(imagem, cor, _losango((lado // 2, lado // 4), lado))
    return imagem


def _cobrir(ecra, disposicao: Disposicao, casa: Casa, cor: tuple) -> None:
    imagem = _tapete(disposicao.lado, cor)
    ecra.blit(imagem, imagem.get_rect(center=disposicao.meio(casa)))


def _contornar(ecra, disposicao: Disposicao, casa: Casa, cor: tuple, linha: int = 3) -> None:
    pontos = _losango(disposicao.meio(casa), disposicao.lado)
    pygame.draw.lines(ecra, tema.FUNDO, True, pontos, tinta.px(linha) + 3)
    pygame.draw.lines(ecra, cor, True, pontos, tinta.px(linha))


def _numerar(ecra, disposicao: Disposicao, casa: Casa, numero: int, cor: tuple) -> None:
    """Uma bola com o número, por cima do edifício."""
    x, y = disposicao.meio(casa)
    raio = max(9, disposicao.lado // 8)
    ponto = (x, y - disposicao.lado // 2)
    pygame.draw.circle(ecra, tema.FUNDO, ponto, raio + 2)
    pygame.draw.circle(ecra, cor, ponto, raio, 2)
    tema.marcar(ecra, str(numero), ponto, round(raio * 1.3), cor)


def _ligar(ecra, disposicao: Disposicao, caminho) -> None:
    pontos = [disposicao.meio(casa) for casa in caminho]
    if len(pontos) > 1:
        pygame.draw.lines(ecra, tema.FUNDO, False, pontos, tinta.px(6))
        pygame.draw.lines(ecra, tema.DESTAQUE, False, pontos, tinta.px(3))


def _rua_nova(ecra, disposicao: Disposicao, casa: Casa) -> None:
    _cobrir(ecra, disposicao, casa, (*tema.DESTAQUE, 190))
    pygame.draw.lines(ecra, tema.FUNDO, True, _losango(disposicao.meio(casa), disposicao.lado), 1)


# Edifícios


def imagem_do_edificio(estado: Estado, tipo: str, casa: Casa, melhorado: bool = False) -> str:
    """A porta fica virada para uma rua que se veja: a de baixo à esquerda ou à direita."""
    x, y = casa
    para_a_linha = (x, y + 1) in estado.estradas or (x + 1, y) not in estado.estradas
    return sprites.do_edificio(tipo, casa, para_a_linha, e_margem(estado, casa), melhorado)


def imagens(estado: Estado) -> dict[Casa, str]:
    return {
        c: imagem_do_edificio(estado, e.tipo, c, e.melhorado) for c, e in estado.edificios.items()
    }


def _bandeira(ecra, disposicao: Disposicao, casa: Casa, dono: int, lado: int) -> None:
    """De quem é: a da cidade 1 é quadrada e a da cidade 2 é um triângulo."""
    x, y = disposicao.meio(casa)
    x -= round(lado * 0.40)
    alto, panos = round(lado * 0.30), max(5, round(lado * 0.13))
    topo = y - alto
    pygame.draw.line(ecra, tema.FUNDO, (x, y), (x, topo), max(1, lado // 48))
    pontos = [(x, topo), (x + panos, topo), (x + panos, topo + panos), (x, topo + panos)]
    if dono:
        pontos = [(x, topo), (x + round(panos * 1.4), topo + panos // 2), (x, topo + panos)]
    pygame.draw.polygon(ecra, tema.JOGADORES[dono], pontos)
    pygame.draw.polygon(ecra, tema.FUNDO, pontos, 1)


def edificio_em(disposicao: Disposicao, estado: Estado, ponto: tuple[int, int]) -> Casa | None:
    """O edifício que se vê num ponto do ecrã, mesmo que o ponto esteja no telhado."""
    x, y = disposicao.camara.casa(ponto)
    # As casas mais abaixo tapam as de cima: procura-se da frente para trás.
    por_ver = [(x + i, y + j) for i in range(3, -1, -1) for j in range(3, -1, -1) if abs(i - j) < 2]
    for casa in sorted(por_ver, key=sum, reverse=True):
        edificio = estado.edificios.get(casa)
        if edificio is None:
            continue
        nome = imagem_do_edificio(estado, edificio.tipo, casa, edificio.melhorado)
        figura, (ax, ay) = sprites.imagem(nome, disposicao.lado)
        meio = disposicao.meio(casa)
        dentro = (ponto[0] - meio[0] + ax, ponto[1] - meio[1] + ay)
        if figura.get_rect().collidepoint(dentro) and figura.get_at(dentro).a > 60:
            return casa
    return None


# Pessoas


def _pe(disposicao: Disposicao, andar: Andar) -> tuple[int, int]:
    return disposicao.camara.ponto(andar.x + 0.5, andar.y + 0.5)


def ponto_da_figura(disposicao: Disposicao, andar: Andar) -> tuple[int, int]:
    """O meio do corpo, em pontos lógicos."""
    x, y = _pe(disposicao, andar)
    return tinta.logico((x, y - disposicao.lado // 8))


def cidadao_em(disposicao: Disposicao, passeio: Passeio, rato) -> Quem | None:
    """O cidadão que anda na rua por baixo do rato."""
    perto = max(9, disposicao.lado / 8 / tinta.escala())
    for quem, andar in passeio.posicoes().items():
        x, y = ponto_da_figura(disposicao, andar)
        if abs(rato[0] - x) <= perto and abs(rato[1] - y) <= 1.3 * perto:
            return quem
    return None


# O que está em pé


def _janelas_acesas(vida: Vida) -> int:
    """De 0 a 4. Na avaria apaga-se tudo, com uma tremura de vez em quando."""
    acesas = round(4 * min(1.0, 1.6 * vida.ambiente.noite))
    if vida.ambiente.apagao:
        treme = int(vida.relogio / 90) % 29 in (0, 2) and not movimento.reduzido()
        return min(acesas, 2) if treme else 0
    return acesas


def _a_porta(disposicao: Disposicao, casa: Casa, animo: float, cor: tuple) -> list[EmPe]:
    """Flores em casa de gente contente, ervas altas onde se vive mal."""
    if TRISTES <= animo < CONTENTES:
        return []
    plantas, coisas = JARDIM if animo >= CONTENTES else ERVAS, []
    for i, (dx, dy) in enumerate(CANTEIROS):
        nome = plantas[(i + casa[0]) % len(plantas)]
        figura = sprites.a_luz(nome, round(disposicao.lado * 0.72), cor)
        sitio = disposicao.camara.ponto(casa[0] + dx, casa[1] + dy)
        coisas.append((sum(casa) + dx + dy + 0.02, figura, sitio))
    return coisas


def _em_pe(disposicao: Disposicao, sessao: Sessao, passeio: Passeio, vida: Vida) -> list[EmPe]:
    estado, lado, camara = sessao.estado_visto, disposicao.lado, disposicao.camara
    coisas: list[EmPe] = []
    ao_vivo = not sessao.a_rever
    as_escuras = {
        j for j in (0, 1) if ao_vivo and sessao.resumos[j].indicadores.energia < 50
        and sessao.resumos[j].balanco.moradores
    }  # fmt: skip
    ambiente = vida.ambiente
    cor = ambiente.cor if ao_vivo else (255, 255, 255)
    # Com um mapa de calor aberto, os edifícios deixam ver o chão.
    alfa = 110 if sessao.mapa_de_calor else 255
    acesas = _janelas_acesas(vida) if ao_vivo else 0
    for casa, nome in imagens(estado).items():
        tamanho = lado
        if ao_vivo and (parte := vida.tamanho(casa)) != 1:
            tamanho = max(8, 4 * round(lado * parte / 4))
        escura = estado.edificios[casa].dono in as_escuras
        tom, brilho = SEM_LUZ if escura else None, 0 if escura else acesas
        if ao_vivo and estado.edificios[casa].tipo == "habitacao":
            animo = sessao.animo.get(casa)
            if animo is None:
                brilho = 0  # ainda ninguém vive aqui
            elif animo < TRISTES:
                tom, brilho = tom or ABANDONO, min(brilho, 1)
            if animo is not None and tamanho == lado and not sessao.mapa_de_calor:
                coisas += _a_porta(disposicao, casa, animo, cor)
        figura = sprites.a_luz(nome, tamanho, cor, brilho, tom, alfa)
        coisas.append((sum(casa) + 1, figura, disposicao.meio(casa)))
    for casa in estado.estradas:
        if estado.regras.mapa.zona(casa) is Zona.RIO:
            figura = sprites.a_luz("ruas/ponte", lado, cor)
            coisas.append((sum(casa) + 0.4, figura, disposicao.meio(casa)))
        elif ao_vivo and tempo.tem_candeeiro(estado, casa):
            figura = tempo.poste(lado, cor, acesas > 0)
            sitio = camara.ponto(casa[0] + 0.12, casa[1] + 0.12)
            coisas.append((sum(casa) + 0.24, figura, sitio))
    if not ao_vivo:
        return coisas
    for quem, andar in passeio.posicoes().items():
        nome = sprites.da_pessoa(sessao.cidadao(quem).perfil, quem.numero)
        passo = int(andar.andado * PASSADAS) % PASSOS
        figura = sprites.pose_a_luz(nome, andar.sentido, passo, round(lado * PESSOA), cor)
        coisas.append((andar.x + andar.y + 1, figura, _pe(disposicao, andar)))
    for carro in vida.carros:
        andar = carro.andar()
        figura = sprites.pose_a_luz(f"carros/{carro.tipo}", andar.sentido, 0, lado, cor)
        coisas.append((andar.x + andar.y + 1, figura, _pe(disposicao, andar)))
    for barco in vida.barcos:
        x, y = camara.ponto(barco.x, barco.y)
        sentido = 0 if barco.sentido > 0 else 1
        figura = sprites.pose_a_luz(f"barcos/{barco.tipo}", sentido, 0, lado, cor)
        coisas.append((barco.x + barco.y, figura, (x, y + round(lado * FUNDURA))))
    return coisas


@lru_cache(maxsize=1024)
def _bola(raio: int, cor: tuple, alfa: int) -> pygame.Surface:
    imagem = pygame.Surface((2 * raio + 1, 2 * raio + 1), pygame.SRCALPHA)
    pygame.draw.circle(imagem, (*cor, alfa), (raio, raio), raio)
    return imagem


def _graos(ecra, disposicao: Disposicao, vida: Vida) -> None:
    lado = disposicao.lado
    for grao in vida.graos:
        x, y = disposicao.meio(grao.casa)
        raio = max(1, round(lado * (grao.raio + grao.cresce * grao.parte)))
        # Poucos tons de cada cor: assim as bolas já feitas servem outra vez.
        cor = tuple(v // 12 * 12 for v in grao.cor)
        bola = _bola(raio, cor, round(9 * (1 - grao.parte)) * 18)
        centro = (x + round(grao.dx * lado), y - round(grao.dy * lado))
        ecra.blit(bola, bola.get_rect(center=centro))


def _ondas(ecra, disposicao: Disposicao, estado: Estado, vida: Vida) -> None:
    """Reflexos que vão e vêm na água. Num rio doente quase não se vêem."""
    lado, camara, mapa = disposicao.lado, disposicao.camara, disposicao.mapa
    largura, altura = ecra.get_size()
    cor = tema.misturar(tema.RIO_MORTO, (205, 236, 250), estado.rio / 100)
    margem = mapa.colunas_distrito + mapa.colunas_margem
    for x in range(margem, mapa.colunas - margem):
        for y in range(-24, mapa.linhas + 24):
            sorte = acaso(x, y, 9)
            fase = (vida.relogio / 2600 + 7 * sorte) % 1
            if sorte > 0.6 or fase > 0.5:
                continue
            px, py = camara.ponto(x + 0.2 + sorte, y + 0.3 + fase)
            if not (0 < px < largura and 0 < py < altura):
                continue
            py += round(lado * FUNDURA)
            meio = round(lado * 0.09 * (1 - abs(4 * fase - 1)))
            if meio > 0:
                pygame.draw.line(ecra, cor, (px - meio, py), (px + meio, py), max(1, lado // 56))


def _faltas(ecra, disposicao: Disposicao, sessao: Sessao, vida: Vida) -> None:
    """Um balão em cada habitação da cidade a que falta luz ou água."""
    raio = max(7, disposicao.lado // 9)
    sobe = round(raio * 0.25 * abs((vida.relogio / 700) % 2 - 1))
    for jogador, resumo in enumerate(sessao.resumos):
        b = resumo.balanco
        faltas = [
            simbolo
            for simbolo, oferta, procura in (
                ("luz", b.energia_oferta, b.energia_procura),
                ("agua", b.agua_oferta, b.agua_procura),
            )
            if b.moradores and oferta < procura
        ]
        if not faltas:
            continue
        for casa, tipo in sessao.estado.do_jogador(jogador):
            if not sessao.regras.edificios[tipo].moradores:
                continue
            x, y = disposicao.meio(casa)
            for i, simbolo in enumerate(faltas):
                cx = x + round((i - (len(faltas) - 1) / 2) * raio * 2.3)
                cy = y - round(disposicao.lado * 0.62) - sobe
                pygame.draw.circle(ecra, tema.FUNDO, (cx, cy), raio + 2)
                pygame.draw.circle(ecra, (250, 250, 244), (cx, cy), raio)
                _simbolo(ecra, simbolo, cx, cy, raio)


def _simbolo(ecra, nome: str, x: int, y: int, r: int) -> None:
    if nome == "luz":
        forma = [(0.15, -0.8), (-0.5, 0.1), (-0.05, 0.1), (-0.2, 0.8), (0.5, -0.15), (0.05, -0.15)]
        pygame.draw.polygon(ecra, (226, 150, 20), [(x + a * r, y + b * r) for a, b in forma])
        return
    pygame.draw.circle(ecra, (40, 130, 200), (x, round(y + 0.25 * r)), max(2, round(0.45 * r)))
    gota = [(x, y - 0.75 * r), (x + 0.42 * r, y + 0.12 * r), (x - 0.42 * r, y + 0.12 * r)]
    pygame.draw.polygon(ecra, (40, 130, 200), gota)


# Escolhas e explicações


def _destacar_legais(ecra, disposicao: Disposicao, sessao: Sessao) -> None:
    """Clareia as casas onde a escolha actual é permitida e escurece as outras."""
    legais, mapa = sessao.casas_legais[sessao.escolha], disposicao.mapa
    for x in range(mapa.colunas):
        for y in range(mapa.linhas):
            if (x, y) in legais:
                _cobrir(ecra, disposicao, (x, y), PODE)
            elif mapa.zona((x, y)) is not Zona.RIO:
                _cobrir(ecra, disposicao, (x, y), VEU)


def _riscadas(ecra, disposicao: Disposicao, sessao: Sessao) -> None:
    """As casas que o CSP riscou ao edifício em foco, com a letra do motivo."""
    plano, altura = sessao.planeamento, max(10, disposicao.lado // 5)
    for casa, motivo in plano.motivos.items():
        if casa in plano.casas:
            continue
        cor = tema.RESTRICOES.get(motivo)
        _cobrir(ecra, disposicao, casa, (*cor, 150) if cor else VEU)
        if letra := tema.LETRAS_DAS_RESTRICOES.get(motivo):
            tema.marcar(ecra, letra, disposicao.meio(casa), altura)
    ruas = plano.proposta.plano.ruas
    for rua in {rua for casa in plano.casas for rua in ruas[casa]}:
        _rua_nova(ecra, disposicao, rua)


def _pesquisa(ecra, disposicao: Disposicao, sessao: Sessao, casa: Casa) -> None:
    """Numera as casas exploradas pela ordem em que saíram da fronteira."""
    em_uso = next((m for m in sessao.comparar_algoritmos(casa) if m.em_uso), None)
    if em_uso is None:
        return
    explorados, altura = em_uso.pesquisa.explorados, max(10, disposicao.lado // 5)
    for i, no in enumerate(explorados):
        cor = tema.misturar(*tema.EXPLORADA, i / max(1, len(explorados) - 1))
        _cobrir(ecra, disposicao, no, (*cor, 215))
    _ligar(ecra, disposicao, em_uso.pesquisa.caminho)
    for i, no in enumerate(explorados, 1):
        x, y = disposicao.meio(no)
        tema.marcar(ecra, str(i), (x, y - altura // 3), altura)


def _fantasmas(disposicao: Disposicao, sessao: Sessao, casa: Casa | None) -> list[EmPe]:
    """Edifícios que ainda não existem: a escolha por baixo do rato e os dos planos."""
    estado = sessao.estado_visto
    if sessao.planeamento:
        plano = sessao.planeamento
        pares, alfa = zip(plano.tipos, plano.casas, strict=False), 215
    elif sessao.a_rever and not sessao.conversa and sessao.vista.registo.plano:
        plano = sessao.vista.registo.plano
        pares, alfa = zip(plano.tipos, plano.casas, strict=True), 130
    elif casa and sessao.escolha and sessao.escolha not in NO_QUE_HA and not sessao.ver_pesquisa:
        if not sessao.prever(casa).legal:
            return []
        pares, alfa = [(sessao.escolha, casa)], 200
    else:
        return []
    return [
        (
            sum(c) + 1,
            sprites.imagem(imagem_do_edificio(estado, tipo, c), disposicao.lado, alfa),
            disposicao.meio(c),
        )
        for tipo, c in pares
    ]


def _no_chao(ecra, disposicao: Disposicao, sessao: Sessao, casa: Casa | None) -> None:
    """O que se pinta por baixo dos edifícios."""
    if sessao.planeamento:
        _riscadas(ecra, disposicao, sessao)
    if sessao.escolha:
        _destacar_legais(ecra, disposicao, sessao)
        if casa and not sessao.ver_pesquisa:
            previsao = sessao.prever(casa)
            for passo in previsao.estrada:
                _rua_nova(ecra, disposicao, passo)
            _contornar(ecra, disposicao, casa, tema.DESTAQUE if previsao.legal else tema.RECUSA)
    elif casa:
        pontos = _losango(disposicao.meio(casa), disposicao.lado)
        pygame.draw.lines(ecra, tema.TEXTO, True, pontos, 2)


def _por_cima(ecra, disposicao: Disposicao, sessao: Sessao, casa, candidata) -> None:
    """Marcas que os edifícios não podem tapar."""
    if sessao.vista and sessao.vista.casa:
        _contornar(ecra, disposicao, sessao.vista.casa, tema.TEXTO, 2)
    if candidata:
        _contornar(ecra, disposicao, candidata, tema.DESTAQUE)
    ficha = None if sessao.a_rever else sessao.ficha()
    if ficha:
        _contornar(ecra, disposicao, ficha.cidadao.habitacao, tema.DESTAQUE)
        if destino := ficha.decisao.escolhida.destino:
            _ligar(ecra, disposicao, destino.caminho)
            _contornar(ecra, disposicao, destino.casa, tema.DESTAQUE)
    if plano := sessao.planeamento:
        for i, c in enumerate(plano.casas):
            cor = tema.DESTAQUE if i == plano.foco else tema.TEXTO
            _contornar(ecra, disposicao, c, cor)
            _numerar(ecra, disposicao, c, i + 1, cor)
    elif sessao.a_rever and not sessao.conversa and sessao.vista.registo.plano:
        for i, c in enumerate(sessao.vista.registo.plano.casas, 1):
            _numerar(ecra, disposicao, c, i, tema.TEXTO)
    if sessao.conversa:
        _explicacao(ecra, disposicao, sessao)
    if casa and sessao.ver_pesquisa:
        _pesquisa(ecra, disposicao, sessao, casa)


def _explicacao(ecra, disposicao: Disposicao, sessao: Sessao) -> None:
    """Realça as casas de que a explicação fala. A vermelho e com um P, as que poluem."""
    estado = sessao.conversa.parecer.estado
    for casa in sessao.conversa.casas:
        polui = estado.dados(casa).poluicao > 0
        cor = tema.RESTRICOES["poluicao"] if polui else tema.DESTAQUE
        _contornar(ecra, disposicao, casa, cor, 4)
        if polui:
            x, y = disposicao.meio(casa)
            altura = max(12, disposicao.lado // 4)
            tema.marcar(ecra, "P", (x, y - disposicao.lado // 2), altura, tema.RECUSA)


# Mapas de calor


def _cor_do_calor(valor: float) -> tuple:
    mau, assim, bom = CALOR
    if valor < 0.5:
        return tema.misturar(mau, assim, 2 * valor)
    return tema.misturar(assim, bom, 2 * valor - 1)


def _calor(ecra, disposicao: Disposicao, sessao: Sessao) -> None:
    for casa in sessao.estado.edificios.keys() - sessao.calor.keys():
        _cobrir(ecra, disposicao, casa, SEM_VALOR)
    for casa, valor in sessao.calor.items():
        cor = _cor_do_calor(round(12 * valor) / 12)
        _cobrir(ecra, disposicao, casa, (*cor, 176))
    if sessao.mapa_de_calor != calor.TRANSPORTES:
        return
    for casa, pessoas in sessao.passagens.items():
        raio = max(2, round(disposicao.lado * min(0.20, 0.05 + 0.02 * pessoas)))
        pygame.draw.circle(ecra, tema.TEXTO, disposicao.meio(casa), raio)


def _legenda_do_calor(ecra, qual: str) -> None:
    titulo, frase = calor.MAPAS[qual]
    caixa = pygame.Rect(EVENTO.x, EVENTO.bottom + 6, tema.medir(frase, 13) + 28, 78)
    caixa.w = max(caixa.w, 300)
    tema.painel(ecra, caixa, 10)
    tema.escrever(ecra, titulo, (caixa.x + 14, caixa.y + 8), 16, tema.DESTAQUE, True)
    dica = (caixa.right - 14, caixa.y + 10)
    tema.escrever(ecra, "M: outro mapa", dica, 13, tema.TEXTO_FRACO, ancora="topright")
    tema.escrever(ecra, frase, (caixa.x + 14, caixa.y + 30), 13)
    x, y = caixa.x + 50, caixa.bottom - 20
    tema.escrever(ecra, "mau", (caixa.x + 14, y + 5), 13, tema.TEXTO_FRACO, ancora="midleft")
    for i in range(24):
        tinta.rect(ecra, _cor_do_calor(i / 23), (x + 7 * i, y, 8, 10))
    tema.escrever(ecra, "bom", (x + 178, y + 5), 13, tema.TEXTO_FRACO, ancora="midleft")


def _flutuantes(ecra, disposicao: Disposicao, vida: Vida) -> None:
    """O que a jogada mudou, a subir do edifício e a desaparecer."""
    for texto in vida.textos:
        x, y = tinta.logico(disposicao.meio(texto.casa))
        parte = texto.idade / texto.dura
        subida = 1 - (1 - parte) ** 3
        y -= round(disposicao.lado * 0.75 / tinta.escala() + 34 * subida)
        if parte > 0.8:  # no fim encolhe, em vez de ficar às transparências
            y -= round(20 * (parte - 0.8))
        for i, (frase, bom) in enumerate(texto.linhas):
            linha = pygame.Rect(0, 0, tema.medir(frase, 15, True) + 18, 21)
            linha.center = (x, y - 23 * (len(texto.linhas) - 1 - i))
            if linha.collidelist(disposicao.tapa) >= 0:
                continue
            tema.painel(ecra, linha, 9)
            cor = tema.CUMPRIDO if bom else tema.RECUSA
            tema.escrever(ecra, frase, linha.center, 15, cor, True, "center")


# Letreiros e mapa pequeno


def _letreiros(ecra, disposicao: Disposicao, sessao: Sessao) -> None:
    """O nome de cada distrito, na borda de cima."""
    mapa = disposicao.mapa
    meio = mapa.colunas_distrito / 2
    for jogador, coluna in ((0, meio), (1, mapa.colunas - meio)):
        x, y = tinta.logico(disposicao.camara.ponto(coluna, -0.6))
        nome = sessao.nomes.distritos[jogador]
        caixa = pygame.Rect(0, 0, tema.medir(nome, 14, True) + 24, 24)
        caixa.center = (x, y)
        if caixa.collidelist(disposicao.tapa) >= 0:
            continue  # via-se através do painel
        tema.painel(ecra, caixa, 9)
        cor = tema.JOGADORES[jogador]
        tema.escrever(ecra, nome, caixa.center, 14, cor, True, "center")


def _eventos(ecra, avisos: list[str]) -> None:
    """Uma faixa por baixo da barra do topo."""
    texto = "  ·  ".join(avisos)
    faixa = pygame.Rect(EVENTO.x, EVENTO.y, tema.medir(texto, 13, True) + 42, EVENTO.h)
    tema.botao(ecra, faixa, principal=True, raio=12)
    centro = (faixa.x + 14, faixa.centery)
    tinta.circle(ecra, tema.FUNDO, centro, 8)
    tema.escrever(ecra, "!", centro, 13, tema.DESTAQUE, True, "center")
    tema.escrever(ecra, texto, (faixa.x + 28, faixa.centery), 13, tema.FUNDO, True, "midleft")


def _passo_do_mini(mapa: Mapa) -> float:
    """Meia largura de cada casa no mapa pequeno, em pontos lógicos."""
    return min((MINIMAPA.w - 12) / (mapa.colunas + mapa.linhas), (MINIMAPA.h - 10) * 2 / 32)


def _no_mini(mapa: Mapa, x: float, y: float) -> tuple[float, float]:
    passo = _passo_do_mini(mapa)
    dx = (x - y) - (mapa.colunas - mapa.linhas) / 2
    dy = (x + y) - (mapa.colunas + mapa.linhas) / 2
    return MINIMAPA.centerx + dx * passo, MINIMAPA.centery + dy * passo / 2


def do_mini(mapa: Mapa, posicao: tuple[int, int]) -> tuple[float, float]:
    """A casa de um clique no mapa pequeno."""
    passo = _passo_do_mini(mapa)
    diferenca = (posicao[0] - MINIMAPA.centerx) / passo + (mapa.colunas - mapa.linhas) / 2
    soma = (posicao[1] - MINIMAPA.centery) * 2 / passo + (mapa.colunas + mapa.linhas) / 2
    return (soma + diferenca) / 2, (soma - diferenca) / 2


def minimapa(ecra, disposicao: Disposicao, sessao: Sessao) -> None:
    """As duas cidades em ponto pequeno e o pedaço que se está a ver."""
    mapa, estado = disposicao.mapa, sessao.estado_visto
    tema.painel(ecra, MINIMAPA, 12)

    def zona(x0, y0, x1, y1, cor) -> None:
        cantos = ((x0, y0), (x1, y0), (x1, y1), (x0, y1))
        tinta.polygon(ecra, cor, [_no_mini(mapa, *c) for c in cantos])

    colunas, linhas, distrito = mapa.colunas, mapa.linhas, mapa.colunas_distrito
    margem = distrito + mapa.colunas_margem
    zona(0, 0, colunas, linhas, (128, 160, 88))
    zona(distrito, 0, colunas - distrito, linhas, (214, 194, 140))
    rio = tema.misturar(tema.RIO_MORTO, tema.RIO_LIMPO, estado.rio / 100)
    zona(margem, 0, colunas - margem, linhas, rio)
    for x, y in estado.estradas:
        zona(x, y, x + 1, y + 1, (104, 100, 96))
    for (x, y), edificio in estado.edificios.items():
        zona(x, y, x + 1, y + 1, tema.JOGADORES[edificio.dono])
    largura, altura = ecra.get_size()
    cantos = [disposicao.camara.mundo(c) for c in ((0, 0), (largura, altura))]
    (ax, ay), (bx, by) = (_no_mini(mapa, *c) for c in cantos)
    vista = pygame.Rect(round(ax), round(ay), round(bx - ax), round(by - ay))
    tinta.rect(ecra, tema.TEXTO, vista.clip(MINIMAPA.inflate(-4, -4)), 1)


def desenhar(
    ecra: pygame.Surface,
    disposicao: Disposicao,
    terreno: Terreno,
    sessao: Sessao,
    passeio: Passeio,
    vida: Vida,
    casa: Casa | None,
    candidata: Casa | None = None,
) -> None:
    """``casa`` é a que está por baixo do rato; ``candidata``, a do Raio-X, se houver."""
    estado = sessao.estado_visto
    terreno.desenhar(ecra, disposicao.camara, estado)
    _ondas(ecra, disposicao, estado, vida)
    if not sessao.a_rever:
        tempo.branquear(ecra, vida, chao=True)
        if (cor := vida.ambiente.cor) != (255, 255, 255):
            tinta.multiplicar(ecra, cor)
        tempo.claroes(ecra, disposicao, estado, _janelas_acesas(vida))
    if sessao.mapa_de_calor:
        _calor(ecra, disposicao, sessao)
    _no_chao(ecra, disposicao, sessao, casa)
    seguido = None if sessao.a_rever or not sessao.seguido else sessao.seguido
    if seguido and (andar := passeio.posicoes().get(seguido)):
        x, y = _pe(disposicao, andar)
        largura = max(12, disposicao.lado // 4)
        caixa = pygame.Rect(0, 0, largura, largura // 2)
        caixa.center = (x, y)
        pygame.draw.ellipse(ecra, tema.DESTAQUE, caixa, max(2, largura // 8))
    coisas = _em_pe(disposicao, sessao, passeio, vida) + _fantasmas(disposicao, sessao, casa)
    area = ecra.get_rect().inflate(2 * disposicao.lado, 3 * disposicao.lado)
    for _, figura, ponto in sorted(coisas, key=lambda c: c[0]):
        if area.collidepoint(ponto):
            sprites.colar(ecra, figura, ponto)
    if not sessao.a_rever:
        tempo.branquear(ecra, vida, chao=False)
    for c, edificio in estado.edificios.items():
        if area.collidepoint(disposicao.meio(c)):
            _bandeira(ecra, disposicao, c, edificio.dono, disposicao.lado)
    if not sessao.a_rever:
        _graos(ecra, disposicao, vida)
        tempo.bandeirinhas(ecra, disposicao, estado, vida)
        tempo.cair(ecra, vida)
        _faltas(ecra, disposicao, sessao, vida)
    _por_cima(ecra, disposicao, sessao, casa, candidata)
    _letreiros(ecra, disposicao, sessao)
    if avisos := sessao.avisos_de_eventos:
        _eventos(ecra, avisos)
    if sessao.mapa_de_calor:
        _legenda_do_calor(ecra, sessao.mapa_de_calor)
    _flutuantes(ecra, disposicao, vida)
