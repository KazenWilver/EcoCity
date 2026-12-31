"""O painel do Willfredy: a lista de conselhos e a árvore do "Porquê?"."""

from dataclasses import dataclass

import pygame

from ecocity.interface import tema, tinta
from ecocity.interface.conselheiros import actual
from ecocity.interface.conversa import Conversa
from ecocity.interface.disposicao import RAIO_X, SEGUINTE, linha_do_conselho
from ecocity.interface.sessao import Sessao
from ecocity.logica.conselheiro import Conselho, Parecer, Porque
from ecocity.logica.termos import Atomo

GRAUS = {"Urgente": "Urgente", "Evita": "Evita", "Recomenda": "Convém"} | {
    "Melhora": "Melhora",
    "Poupa": "Poupa",
}
RECUO = 15  # de cada nível da explicação
ALTURA_LINHA = 16


def _para_quem(parecer: Parecer, conselho: Conselho) -> str:
    """``3 habitações``, ou o rio, ou a cidade."""
    alvos = [f.termos[1] for f in conselho.factos]
    casas = sum(isinstance(alvo, tuple) for alvo in alvos)
    if casas:
        return f"{casas} habitaç{'ões' if casas > 1 else 'ão'}"
    return parecer.nome(alvos[0])


def conselhos(ecra: pygame.Surface, sessao: Sessao, rato) -> None:
    """A lista do Willfredy: o que fazer, por ordem de importância."""
    area, parecer = RAIO_X, sessao.conversa.parecer
    titulo = "A lógica desta jogada" if sessao.conversa.do_rival else actual().titulo
    tema.moldura(ecra, area, titulo)
    x = area.x + 14
    if not parecer.conselhos:
        texto = "A cidade está equilibrada. Não vejo nenhum problema."
        tema.escrever(ecra, texto, (x, area.y + 40), 14)
    for i, conselho in enumerate(sessao.conversa.visiveis):
        linha = linha_do_conselho(i)
        sobre = linha.collidepoint(rato)
        if sobre:
            tinta.rect(ecra, tema.PAINEL_CLARO, linha, border_radius=5)
        tema.escrever(
            ecra, GRAUS[conselho.grau], (x, linha.y + 2), 13, tema.GRAUS[conselho.grau], True
        )
        nome = sessao.regras.edificios[conselho.tipo].nome
        tema.escrever(ecra, nome, (x + 66, linha.y + 2), 14)
        texto = _para_quem(parecer, conselho)
        tema.escrever(ecra, texto, (x + 212, linha.y + 3), 13, tema.TEXTO_FRACO)
        cor = tema.DESTAQUE if sobre else tema.TEXTO
        tema.escrever(ecra, "Porquê?", (linha.right - 6, linha.y + 3), 13, cor, sobre, "topright")
    texto = (
        f"{len(parecer.percebidos)} factos, {len(parecer.saber.regras_usadas)} regras usadas, "
        f"{len(parecer.saber.conclusoes)} conclusões."
    )
    pagina, paginas = sessao.conversa.pagina + 1, sessao.conversa.paginas
    if paginas > 1:
        texto = f"Página {pagina} de {paginas}. Clica aqui para ver a seguinte."
    _rodape(ecra, texto, rato, clicavel=paginas > 1)


def _rodape(ecra: pygame.Surface, texto: str, rato, clicavel: bool) -> None:
    if clicavel and SEGUINTE.collidepoint(rato):
        tinta.rect(ecra, tema.PAINEL_CLARO, SEGUINTE, border_radius=4)
    tema.escrever(ecra, texto, (SEGUINTE.x + 6, SEGUINTE.y + 2), 12, tema.TEXTO_FRACO)


@dataclass(frozen=True)
class LinhaPorque:
    """Um facto da explicação, já partido em linhas que cabem no painel."""

    facto: Atomo
    regra: str | None
    nivel: int
    dobrada: bool  # tem ramos que não couberam
    textos: list[str]
    rect: pygame.Rect


def _achatar(porque: Porque, niveis: int, nivel: int = 0) -> list[tuple[Porque, int]]:
    ramos = porque.ramos if nivel < niveis else ()
    return [(porque, nivel), *(p for r in ramos for p in _achatar(r, niveis, nivel + 1))]


def linhas_do_porque(conversa: Conversa) -> list[LinhaPorque]:
    """A explicação à vista. Se não couber toda, os níveis de baixo ficam por abrir."""
    raiz = conversa.porque
    for niveis in range(raiz.altura, 0, -1):
        linhas, y = [], RAIO_X.y + 36
        for ramo, nivel in _achatar(raiz, niveis):
            x = RAIO_X.x + 14 + RECUO * nivel
            texto = ramo.frase
            if ramo.outras_razoes:
                fim = "razões" if ramo.outras_razoes > 1 else "razão"
                texto += f", e por mais {ramo.outras_razoes} {fim}"
            dobrada = nivel == niveis and bool(ramo.ramos)
            if dobrada:
                texto += " […]"
            textos = tema.partir(texto, RAIO_X.right - 44 - x, 13, nivel == 0)
            rect = pygame.Rect(x - 4, y, RAIO_X.right - 8 - x, ALTURA_LINHA * len(textos))
            linhas.append(LinhaPorque(ramo.facto, ramo.regra, nivel, dobrada, textos, rect))
            y = rect.bottom
        if y <= SEGUINTE.y:
            break
    return linhas


def porque(ecra: pygame.Surface, conversa: Conversa, rato) -> None:
    """A árvore: cada linha é verdade porque são verdade as que estão mais à direita."""
    area = RAIO_X
    titulo = "Porquê esta jogada?" if conversa.do_rival else f"{actual().nome}: porquê?"
    tema.moldura(ecra, area, titulo)
    linhas = linhas_do_porque(conversa)
    for linha in linhas:
        x, y = linha.rect.x + 4, linha.rect.y
        cor = tema.TEXTO if linha.regra else tema.TEXTO_FRACO
        if linha.nivel == 0:
            cor = tema.DESTAQUE
        else:
            meio = y + ALTURA_LINHA // 2
            tinta.lines(
                ecra, tema.CONTORNO, False, [(x - 10, y - 1), (x - 10, meio), (x - 4, meio)], 1
            )
            if linha.regra and linha.rect.collidepoint(rato):
                tinta.rect(ecra, tema.PAINEL_CLARO, linha.rect, border_radius=4)
        for i, texto in enumerate(linha.textos):
            posicao = (x, y + ALTURA_LINHA * i)
            tema.escrever(ecra, texto, posicao, 13, cor, linha.nivel == 0)
        if linha.regra:
            fim = (area.right - 14, y)
            tema.escrever(ecra, linha.regra, fim, 13, tema.DESTAQUE, True, "topright")

    lugar, total = conversa.lugar
    texto = "Cada linha é verdade porque são verdade as que tem por baixo."
    if any(linha.dobrada for linha in linhas):
        texto = "Clica numa linha com […] para ver o resto."
    if total > 1:
        texto = f"Explicação {lugar} de {total}. Clica aqui para ver a seguinte."
    _rodape(ecra, texto, rato, clicavel=total > 1)
