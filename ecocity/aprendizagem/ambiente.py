"""O EcoCity com a interface do Gymnasium. Só o treino precisa deste ficheiro."""

from random import Random

import gymnasium
from gymnasium.spaces import Discrete

from ecocity.agentes.aprendiz import AREAS, areas_em_falta, cumprir
from ecocity.agentes.presidentes import criar
from ecocity.aprendizagem.qlearning import POSSIVEIS
from ecocity.aprendizagem.situacao import QUANTAS, resumir
from ecocity.logica.conhecimento import Base
from ecocity.logica.conselheiro import aconselhar
from ecocity.nucleo.accoes import aplicar_accao
from ecocity.nucleo.cenario import cenario_sorteado
from ecocity.nucleo.estado import Estado, estado_inicial
from ecocity.nucleo.indicadores import ids
from ecocity.nucleo.regras import Regras


class CidadeEnv(gymnasium.Env):
    """Uma partida contra um adversário fixo. Um passo é a minha jogada e a resposta dele."""

    observation_space = Discrete(QUANTAS)
    action_space = Discrete(len(AREAS))

    def __init__(self, regras: Regras, base: Base, adversario: str = "reactivo"):
        self.regras, self.base, self.adversario = regras, base, adversario
        self.lado = 0
        self.estado: Estado | None = None

    def reset(self, *, seed: int | None = None, options: dict | None = None) -> tuple[int, dict]:
        """A semente decide a cidade em que jogo e se o mapa começa vazio.

        ``options`` pode fixar um dos dois, por exemplo ``{"lado": 1, "vazio": False}``.
        """
        super().reset(seed=seed)
        semente = int(self.np_random.integers(2**31)) if seed is None else seed
        acaso = Random(f"treino-{semente}")
        comeco = {"lado": acaso.randrange(2), "vazio": acaso.random() < 0.5} | (options or {})
        self.lado = comeco["lado"]
        self._rival = criar(self.adversario, self.base, semente)
        self.estado = (
            estado_inicial(self.regras)
            if comeco["vazio"]
            else cenario_sorteado(self.regras, semente)
        )
        self._esperar_a_vez()
        return self._observar()

    def step(self, action: int) -> tuple[int, float, bool, bool, dict]:
        antes = self._vantagem()
        self.estado = aplicar_accao(self.estado, cumprir(self.estado, AREAS[action], self._parecer))
        self._esperar_a_vez()
        recompensa = self._vantagem() - antes
        if self._desastre():
            recompensa -= self.regras["qlearning"]["castigo"]
        numero, info = self._observar()
        return numero, recompensa, self.estado.resultado is not None, False, info

    def _esperar_a_vez(self) -> None:
        while self.estado.resultado is None and self.estado.jogador != self.lado:
            self.estado = aplicar_accao(self.estado, self._rival.escolher(self.estado))

    def _observar(self) -> tuple[int, dict]:
        """A situação e as áreas que se podem escolher nela."""
        self._parecer = aconselhar(self.estado, self.lado, self.base)
        possiveis = areas_em_falta(self._parecer)
        return resumir(self.estado, self.lado).numero, {POSSIVEIS: possiveis}

    def _vantagem(self) -> float:
        return ids(self.estado, self.lado) - ids(self.estado, 1 - self.lado)

    def _desastre(self) -> bool:
        """O rio morreu ou a minha cidade foi à falência."""
        if self.estado.resultado is None:
            return False
        limite = self.regras["economia"]["turnos_falencia"]
        return self.estado.rio <= 0 or self.estado.cidades[self.lado].turnos_negativos >= limite
