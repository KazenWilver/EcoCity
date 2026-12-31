"""O algoritmo, sem a cidade: árvores inventadas e o jogo do galo."""

import random

import pytest

from ecocity.pesquisa.minimax import minimax


class Arvore:
    """Um nó é um número (folha) ou uma lista de nós. Quem maximiza joga nos níveis pares."""

    def jogadas(self, estado):
        return range(len(estado[0]))

    def aplicar(self, estado, i):
        return estado[0][i], not estado[1]

    def maximiza(self, estado):
        return estado[1]

    def acabou(self, estado):
        return not isinstance(estado[0], list)

    def valor(self, estado):
        return estado[0] if self.acabou(estado) else 0


def procurar(arvore, profundidade, **opcoes):
    return minimax(Arvore(), (arvore, True), profundidade, **opcoes)


def test_escolhe_o_melhor_dos_piores_casos():
    """O exemplo do parque solar e da central, de DECISOES.md, secção 3.3."""
    analise = procurar([[6, 3], [-2, 9]], 2)
    assert (analise.melhor.jogada, analise.melhor.valor, analise.melhor.resposta) == (0, 3, 1)
    central = analise.avaliadas[1]
    assert (central.valor, central.exacto) == (-2, False)
    assert analise.cortados == 1  # o +9 nem se abriu


def _ao_acaso(sorteio, niveis):
    if niveis == 0 or sorteio.random() < 0.1:
        return sorteio.randint(-5, 5)  # poucos valores, para haver empates
    return [_ao_acaso(sorteio, niveis - 1) for _ in range(sorteio.randint(1, 4))]


def _forca_bruta(no, maximiza=True):
    if not isinstance(no, list):
        return no
    return (max if maximiza else min)(_forca_bruta(n, not maximiza) for n in no)


def test_com_e_sem_cortes_da_o_mesmo_valor_que_a_forca_bruta():
    sorteio, com, sem = random.Random(7), 0, 0
    for _ in range(300):
        arvore = [_ao_acaso(sorteio, 4) for _ in range(3)]
        rapida, completa = (procurar(arvore, 5, cortes=c) for c in (True, False))
        certo = _forca_bruta(arvore)
        assert rapida.melhor.valor == completa.melhor.valor == certo
        assert _forca_bruta(arvore[rapida.melhor.jogada], False) == certo
        assert rapida.melhor.exacto
        # Um valor cortado é um limite: a jogada vale isso ou menos.
        for avaliada in rapida.avaliadas:
            verdade = _forca_bruta(arvore[avaliada.jogada], False)
            assert verdade == avaliada.valor if avaliada.exacto else verdade <= avaliada.valor
        com, sem = com + rapida.nos, sem + completa.nos
    assert com < 0.8 * sem


def test_sem_nos_que_cheguem_fica_a_volta_anterior():
    # À primeira vista valem o mesmo. A 2 jogadas, a segunda é melhor.
    arvore = [[1, 1], [5, 5]]
    assert procurar(arvore, 2).melhor.jogada == 1
    curta = procurar(arvore, 2, max_nos=4)
    assert (curta.profundidade, curta.melhor.jogada, curta.nos) == (1, 0, 4)
    with pytest.raises(ValueError, match="nós"):
        procurar(arvore, 2, max_nos=1)


def test_sem_tempo_ainda_responde():
    """A primeira volta acaba sempre, mesmo com o prazo já passado."""
    apressada = procurar([[1, 1], [5, 5]], 2, max_ms=0)
    assert (apressada.profundidade, apressada.nos) == (1, 2)


LINHAS = [(0, 1, 2), (3, 4, 5), (6, 7, 8), (0, 3, 6), (1, 4, 7), (2, 5, 8), (0, 4, 8), (2, 4, 6)]


class Galo:
    """O tabuleiro são 9 letras: ``X``, ``O`` ou ``.``. O ``X`` começa."""

    def __init__(self, eu):
        self.eu = eu

    def vez(self, tabuleiro):
        return "X" if tabuleiro.count("X") == tabuleiro.count("O") else "O"

    def vencedor(self, tabuleiro):
        for a, b, c in LINHAS:
            if tabuleiro[a] != "." and tabuleiro[a] == tabuleiro[b] == tabuleiro[c]:
                return tabuleiro[a]
        return None

    def jogadas(self, tabuleiro):
        return [i for i, letra in enumerate(tabuleiro) if letra == "."]

    def aplicar(self, tabuleiro, i):
        return tabuleiro[:i] + self.vez(tabuleiro) + tabuleiro[i + 1 :]

    def maximiza(self, tabuleiro):
        return self.vez(tabuleiro) == self.eu

    def acabou(self, tabuleiro):
        return self.vencedor(tabuleiro) is not None or "." not in tabuleiro

    def valor(self, tabuleiro):
        vencedor = self.vencedor(tabuleiro)
        return 0 if vencedor is None else 1 if vencedor == self.eu else -1


@pytest.mark.parametrize("eu", ["X", "O"])
def test_no_jogo_do_galo_nunca_perde(eu):
    """Contra todas as jogadas possíveis do adversário, a começar e a responder."""
    galo, por_ver, vistos, fins = Galo(eu), ["." * 9], set(), []
    while por_ver:
        tabuleiro = por_ver.pop()
        if tabuleiro in vistos:
            continue
        vistos.add(tabuleiro)
        if galo.acabou(tabuleiro):
            fins.append(galo.valor(tabuleiro))
        elif galo.maximiza(tabuleiro):
            jogada = minimax(galo, tabuleiro, 9).melhor.jogada
            por_ver.append(galo.aplicar(tabuleiro, jogada))
        else:
            por_ver += [galo.aplicar(tabuleiro, i) for i in galo.jogadas(tabuleiro)]
    assert min(fins) == 0 and max(fins) == 1
