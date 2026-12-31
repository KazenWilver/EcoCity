"""O Q-learning, primeiro na grelha do professor, onde se sabe a resposta certa."""

from random import Random

import pytest

from ecocity.aprendizagem.qlearning import Passo, Tabela, exploracao, treinar, viver


class Grelha:
    """O mundo 5 × 5 do mini tutorial: mesmos obstáculos, recompensas e limite de passos."""

    LADO, OBJECTIVO, PAREDES = 5, (4, 4), {(1, 1), (1, 2), (3, 2)}
    ACCOES = ((0, -1), (0, 1), (-1, 0), (1, 0))

    def _numero(self):
        return self.casa[1] * self.LADO + self.casa[0]

    def reset(self, *, seed=None, options=None):
        self.casa, self.passos = (0, 0), 0
        return self._numero(), {}

    def step(self, accao):
        dx, dy = self.ACCOES[accao]
        nova = self.casa[0] + dx, self.casa[1] + dy
        bateu = nova in self.PAREDES or not all(0 <= c < self.LADO for c in nova)
        if not bateu:
            self.casa = nova
        self.passos += 1
        chegou = self.casa == self.OBJECTIVO
        recompensa = 100 if chegou else -5 if bateu else -1
        return self._numero(), recompensa, chegou, self.passos >= 60, {}


def treinar_na_grelha(semente):
    tabela, grelha = Tabela(4), Grelha()

    def jogar(tabela, epsilon, numeros):
        return [viver(grelha, tabela, Random(f"{semente}-{n}"), epsilon, n) for n in numeros]

    opcoes = {"partidas": 1800, "ronda": 1, "epsilon": (0.15, 0.15), "alfa": 0.2, "gama": 0.95}
    assert list(treinar(tabela, jogar, **opcoes))[-1] == 1800
    return tabela, grelha


@pytest.mark.parametrize("semente", range(5))
def test_na_grelha_do_professor_chega_em_8_passos(semente):
    tabela, grelha = treinar_na_grelha(semente)
    passos = viver(grelha, tabela, Random(semente), 0, 0)
    assert len(passos) == 8
    assert passos[-1].acabou
    # O valor certo do começo: 100 daqui a 7 passos, menos 1 por cada passo até lá.
    certo = 100 * 0.95**7 - sum(0.95**i for i in range(7))
    assert max(tabela.notas(0)) == pytest.approx(certo, abs=0.5)


def test_uma_actualizacao_e_a_conta_das_decisoes():
    """2 + 0,2 × (3 + 0,95 × 10 − 2) = 4,1. Está em DECISOES.md, 4.7."""
    tabela = Tabela(2)
    tabela.repor(0, [2.0, 0.0], [99, 0])
    tabela.repor(1, [10.0, 7.0], [0, 0])
    tabela.aprender(Passo(0, 0, 3, 1, False), 0.2, 0.95)
    assert tabela.notas(0) == pytest.approx([4.1, 0])
    assert tabela.visitas(0) == [100, 0]


def test_as_primeiras_experiencias_fazem_a_media():
    tabela = Tabela(1)
    for recompensa in (4, 8, 3):
        tabela.aprender(Passo(0, 0, recompensa, 1, True), 0.1, 0.95)
    assert tabela.notas(0) == pytest.approx([5])


def test_so_conta_com_as_accoes_possiveis():
    """No estado seguinte, a melhor nota é de uma acção que ali não se pode fazer."""
    tabela = Tabela(2)
    tabela.repor(1, [10.0, 4.0], [1, 1])
    tabela.aprender(Passo(0, 0, 0, 1, False, (1,)), 1, 0.5)
    assert tabela.notas(0) == [2, 0]
    assert tabela.escolher(1, Random(0), possiveis=(1,)) == 1
    assert {tabela.escolher(1, Random(n), 1.0, (1,)) for n in range(20)} == {1}


def test_no_ultimo_passo_nao_ha_futuro():
    tabela = Tabela(1)
    tabela.repor(1, [10.0], [1])
    tabela.aprender(Passo(0, 0, 3, 1, True), 0.5, 0.95)
    assert tabela.notas(0) == [3]


def test_estuda_do_fim_para_o_principio():
    """O que se ganhou no fim chega ao primeiro estado num só episódio."""
    tabela = Tabela(1)
    tabela.estudar([Passo(0, 0, 0, 1, False), Passo(1, 0, 8, 2, True)], 0.5, 1)
    assert (tabela.notas(1), tabela.notas(0)) == ([8], [8])


def test_escolhe_a_melhor_nota_e_sorteia_os_empates():
    tabela = Tabela(3)
    tabela.repor(0, [1.0, 5.0, 5.0], [1, 1, 1])
    acaso = Random(0)
    assert {tabela.escolher(0, acaso) for _ in range(50)} == {1, 2}
    assert {tabela.escolher(0, acaso, 1.0) for _ in range(50)} == {0, 1, 2}
    assert {tabela.escolher(99, acaso) for _ in range(50)} == {0, 1, 2}
    assert tabela.estados == [0]  # perguntar não cria linhas


def test_a_exploracao_desce_ate_meio_do_treino():
    assert [exploracao(n, 100, 1.0, 0.2) for n in (0, 25, 50, 90)] == pytest.approx(
        [1.0, 0.6, 0.2, 0.2]
    )
