"""O plano do jogador, por trás do botão "Onde construir?". Não usa Pygame."""

from collections import Counter

from ecocity.csp.plano_urbano import (
    AGUA,
    ESPACO,
    LIGACAO,
    ORCAMENTO,
    POLUICAO,
    SERVICO,
    Proposta,
    propor,
)
from ecocity.nucleo.estado import Estado
from ecocity.nucleo.mapa import Casa

RELAXAR = {
    POLUICAO: "aceitar poluição perto das pessoas",
    SERVICO: "aceitar um serviço longe das habitações",
    AGUA: "aceitar a estação de água longe do rio",
    ORCAMENTO: "arranjar mais dinheiro",
}


class Planeamento:
    """Os edifícios escolhidos e a resposta do CSP, que se refaz a cada mudança."""

    def __init__(self, estado: Estado, jogador: int):
        self.estado, self.jogador = estado, jogador
        self.tipos: list[str] = []
        self.foco = 0  # edifício de que se mostram as casas riscadas
        self._casas: list[Casa] = []  # as da última resposta, para o plano não saltar
        self._resolver()

    @property
    def opcoes(self) -> dict:
        return self.estado.regras["csp"]

    @property
    def cheio(self) -> bool:
        return len(self.tipos) >= self.opcoes["max_edificios"]

    @property
    def casas(self) -> tuple[Casa, ...]:
        """Uma casa por edifício. Vazio se não houver solução."""
        return self.proposta.casas or ()

    def _resolver(self) -> None:
        self.proposta: Proposta = propor(self.estado, self.jogador, self.tipos, self._casas)
        if self.proposta.casas is not None:
            self._casas = list(self.proposta.casas)
        self._ver_motivos()

    def _ver_motivos(self) -> None:
        """Porque é que o edifício em foco não pode ficar em cada casa do mapa."""
        self.motivos: dict[Casa, str] = {}
        if not self.tipos:
            return
        plano, solucao = self.proposta.plano, self.proposta.resposta.solucao
        mapa = self.estado.regras.mapa
        for casa in ((x, y) for x in range(mapa.colunas) for y in range(mapa.linhas)):
            if motivo := plano.porque_nao(self.foco, casa, solucao):
                self.motivos[casa] = motivo

    # Pedidos

    def juntar(self, tipo: str) -> None:
        self.tipos.append(tipo)
        self.foco = len(self.tipos) - 1
        self._resolver()

    def construido(self, i: int, estado: Estado) -> None:
        """O edifício ``i`` já está no mapa: sai do plano."""
        self.estado = estado
        self.tirar(i)

    def tirar(self, i: int) -> None:
        del self.tipos[i]
        del self._casas[i : i + 1]
        self.foco = max(0, min(self.foco, len(self.tipos) - 1))
        self._resolver()

    def focar(self, i: int) -> None:
        if i < len(self.tipos):
            self.foco = i
            self._ver_motivos()

    def mudar_estado(self, estado: Estado) -> None:
        self.estado = estado
        self._resolver()

    # Explicações

    def nome(self, i: int) -> str:
        return self.estado.regras.edificios[self.tipos[i]].nome

    def contar_motivos(self) -> list[tuple[str, int]]:
        """Quantas casas riscou cada família. Fora as que nunca se podem usar."""
        contas = Counter(self.motivos.values())
        return [(f, n) for f, n in contas.most_common() if f != LIGACAO]

    def _descrever(self, familia: str) -> str:
        tipo, regras = self.tipos[self.foco], self.estado.regras
        if familia == POLUICAO:
            perto = "uma indústria ou central"
            if regras.edificios[tipo].poluicao > 0:
                sensiveis = self.opcoes["longe_de_poluentes"]
                perto = " ou ".join(regras.edificios[t].nome.lower() for t in sensiveis)
            return f"a menos de {self.opcoes['distancia_poluentes']} casas de {perto}"
        if familia == SERVICO:
            maximo = regras["distancias"][tipo]
            return f"não há nenhuma habitação a {maximo} casas ou menos"
        return {
            LIGACAO: "não se pode construir nesta casa",
            ESPACO: "choca com outro edifício do plano ou com a rua dele",
            AGUA: f"a mais de {self.opcoes['distancia_rio']} casas do rio",
            ORCAMENTO: "a rua até aqui passa o dinheiro previsto",
        }[familia]

    def explicar(self, casa: Casa) -> tuple[bool, str] | None:
        """Se a casa serve e o que dizer dela. ``None`` se ainda não há plano."""
        if not self.tipos:
            return None
        if casa in self.casas:
            i = self.casas.index(casa)
            custo = self.proposta.plano.custos[i][casa]
            return True, f"{i + 1}. {self.nome(i)}: {custo} moedas. Clica para construir"
        nome = self.nome(self.foco)
        if motivo := self.motivos.get(casa):
            return False, f"{nome}: {self._descrever(motivo)}"
        if not self.casas:
            return True, f"{nome}: aqui podia, mas os outros não cabem todos"
        return True, f"{nome}: esta casa também servia"

    def conselhos(self) -> list[str]:
        """O que relaxar quando não há solução. Basta seguir um."""
        return [" e ".join(RELAXAR[f] for f in fs) for fs in self.proposta.relaxar]
