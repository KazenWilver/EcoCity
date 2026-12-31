"""O painel do F5: o estilo que a IA adivinha, o desafio e a missão. Ou a carta do estudo."""

import pygame

from ecocity.aprendizagem.acompanhamento import Acompanhamento
from ecocity.aprendizagem.modelo import Sinal
from ecocity.interface import tema, tinta
from ecocity.interface.conselheiros import actual
from ecocity.interface.disposicao import RAIO_X
from ecocity.interface.nomes import AREAS
from ecocity.interface.sessao import Sessao

LARGURA_TEXTO = RAIO_X.w - 28
JOGADAS = {
    "habitacao": "habitações",
    "comercio": "comércio",
    "poluentes": "indústria e gasóleo",
    "energia_limpa": "energia solar",
    "agua": "água",
    "verde": "parques e reciclagem",
    "servicos": "escolas e clínicas",
    "mobilidade": "paragens",
    "poupar": "poupar",
    "demolir": "demolir",
}
GOSTOS = {"economia": "economia", "ambiente": "ambiente", "pessoas": "serviços"}


def explicar(sinal: Sinal) -> str:
    """``Parques e reciclagem: 40 % das jogadas (o normal é 12 %)``."""
    grupo, _, nome = sinal.entrada.partition("_")
    if sinal.entrada.startswith("por_gosto_"):
        texto, fim = f"{GOSTOS[sinal.entrada[10:]]} sem {actual().com_artigo} pedir", " %"
    elif grupo == "jogadas":
        texto, fim = f"{JOGADAS[nome]} nas jogadas", " %"
    elif grupo == "pior":
        texto, fim = f"turnos com {AREAS[nome].lower()} em último", " %"
    else:
        texto, fim = {"saldo": "saldo médio", "poluicao": "poluição média"}[grupo], ""
    vezes = 100 if fim else 1
    valores = f"{vezes * sinal.valor:.0f}{fim} (normal: {vezes * sinal.normal:.0f}{fim})"
    return f"{texto[0].upper()}{texto[1:]}: {valores}"


def estrela(ecra: pygame.Surface, centro: tuple[int, int], raio: int, cor: tuple) -> None:
    """Desenhada, porque nem todas as letras têm o símbolo."""
    eixo = pygame.Vector2(0, -1)
    pontos = [
        centro + eixo.rotate(36 * i) * (raio if i % 2 == 0 else 0.45 * raio) for i in range(10)
    ]
    tinta.polygon(ecra, cor, pontos)


def _estilo(ecra: pygame.Surface, segue: Acompanhamento, x: int, y: int) -> None:
    nomes = {id_: e["nome"] for id_, e in segue.regras["estilos"].items()}
    if segue.modelo is None:
        texto = "Falta o ficheiro do modelo: a IA não adivinha o teu estilo."
        tema.escrever(ecra, texto, (x, y), 13, tema.TEXTO_FRACO)
        return
    previsto = segue.previsto
    for i, (id_, nome) in enumerate(nomes.items()):
        parte = previsto.probabilidades[id_] if previsto else 0
        eleito = previsto is not None and id_ == previsto.estilo
        cor, linha = tema.DESTAQUE if eleito else tema.TEXTO, y + 18 * i
        tema.escrever(ecra, nome, (x, linha), 13, cor, eleito)
        barra = pygame.Rect(x + 108, linha + 5, 230, 8)
        tinta.rect(ecra, tema.FUNDO, barra, border_radius=3)
        if parte:
            cheia = pygame.Rect(barra.x, barra.y, max(2, round(barra.w * parte)), barra.h)
            tinta.rect(ecra, cor, cheia, border_radius=3)
        texto = f"{100 * parte:.0f} %" if previsto else "–"
        fim = (RAIO_X.right - 14, linha)
        tema.escrever(ecra, texto, fim, 13, cor, eleito, "topright")
    y += 76
    if previsto is None:
        faltam = segue.modelo.primeiro_turno - segue.historico.turnos
        quando = "no fim deste turno" if faltam == 1 else f"daqui a {faltam} turnos"
        texto = f"Ainda te estou a conhecer. Respondo {quando}."
        tema.escrever(ecra, texto, (x, y), 13, tema.TEXTO_FRACO)
        return
    linhas = [explicar(s) for s in segue.sinais] or ["Nada de especial pesou na resposta."]
    if previsto.confianca < segue.regras["estilo"]["confianca"]:
        linhas = [*linhas[:1], "Com tão pouca certeza, o rival ignora esta resposta."]
    for i, linha in enumerate(linhas):
        tema.escrever(ecra, linha, (x, y + 16 * i), 13, tema.TEXTO_FRACO)


def _desafio(ecra: pygame.Surface, segue: Acompanhamento, minimax: bool, x: int, y: int) -> None:
    """A barra de D, com os limites para subir (em cima) e para descer (em baixo)."""
    desafio = segue.desafio
    tema.escrever(ecra, "Desafio", (x, y), 13, tema.DESTAQUE, True)
    barra = pygame.Rect(x + 108, y + 5, 230, 8)
    tinta.rect(ecra, tema.FUNDO, barra, border_radius=3)
    cheia = pygame.Rect(barra.x, barra.y, max(2, round(barra.w * desafio.valor)), barra.h)
    tinta.rect(ecra, tema.TEXTO, cheia, border_radius=3)
    for forca in desafio.forcas[1:]:
        for limite, de, ate in ((forca.sobe, -5, 0), (forca.desce, barra.h, barra.h + 5)):
            lugar = barra.x + round(barra.w * limite)
            comeco, fim = (lugar, barra.y + de), (lugar, barra.y + ate)
            tinta.line(ecra, tema.DESTAQUE, comeco, fim, 2)
    nome = desafio.forca.nome if minimax else f"{desafio.valor:.2f}".replace(".", ",")
    fim = (RAIO_X.right - 14, y)
    tema.escrever(ecra, nome, fim, 13, tema.TEXTO, True, "topright")
    if desafio.ids is None:
        contra = "à frente da do rival" if segue.adapta else "acima do normal"
        texto = f"Sobe se a tua cidade for {contra}, e desce no caso contrário."
    else:
        quem = "o rival tem" if segue.adapta else "o normal é"
        mudou = {1: "subiu", 0: "ficou igual", -1: "desceu"}[desafio.mudanca]
        texto = (
            f"Turno {desafio.turno}: IDS {desafio.ids:.0f}, "
            f"{quem} {desafio.referencia:.0f}. O desafio {mudou}."
        )
    tema.escrever(ecra, texto, (x, y + 18), 13, tema.TEXTO_FRACO)


def _missao(ecra: pygame.Surface, segue: Acompanhamento, acabou: bool, x: int, y: int) -> None:
    tema.escrever(ecra, "Missão", (x, y), 13, tema.DESTAQUE, True)
    for i in range(segue.estrelas):
        estrela(ecra, (RAIO_X.right - 22 - 18 * i, y + 8), 8, tema.DESTAQUE)
    missao = segue.missao
    if missao:
        texto = f"{AREAS[missao.area]} a {missao.alvo}, até ao turno {missao.prazo}"
        porque = "É a tua área mais fraca."
        if missao.estilo:
            nome = segue.regras["estilos"][missao.estilo]["nome"].lower()
            porque = f"Quem joga como {nome} costuma descurá-la."
    else:
        primeira = segue.regras["missoes"]["primeira"]
        cedo = not acabou and segue.historico.turnos < primeira
        texto = f"A primeira chega no turno {primeira + 1}." if cedo else "Não há mais missões."
        porque = "Cada missão cumprida vale uma estrela no teu perfil."
    tema.escrever(ecra, texto, (x + 108, y), 13)
    tema.escrever(ecra, porque, (x, y + 18), 13, tema.TEXTO_FRACO)


def _carta(ecra: pygame.Surface, sessao: Sessao) -> None:
    carta = sessao.regras["estilos"][sessao.estudo.carta]
    tema.moldura(ecra, RAIO_X, "A tua carta")
    x, y = RAIO_X.x + 14, RAIO_X.y + 44
    tema.escrever(ecra, carta["nome"], (x, y), 20, tema.DESTAQUE, True)
    y += 34
    for texto in (carta["carta"], "Joga assim até ao fim. A IA não sabe que carta te saiu."):
        for linha in tema.partir(texto, LARGURA_TEXTO, 15):
            tema.escrever(ecra, linha, (x, y), 15)
            y += 21
        y += 10


def desenhar(ecra: pygame.Surface, sessao: Sessao) -> None:
    if sessao.estudo:
        _carta(ecra, sessao)
        return
    segue = sessao.acompanhamento
    tema.moldura(ecra, RAIO_X, "O teu estilo")
    x, y = RAIO_X.x + 14, RAIO_X.y + 36
    _estilo(ecra, segue, x, y)
    _desafio(ecra, segue, sessao.rival == "minimax", x, y + 118)
    _missao(ecra, segue, sessao.acabou, x, y + 166)
