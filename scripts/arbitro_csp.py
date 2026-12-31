"""Juízes do plano urbano. Não usam ``ecocity.csp``: repetem as regras de outra forma.

Só para testes e experiências. O OR-Tools não vai no executável.
"""

from ortools.sat.python import cp_model

from ecocity.nucleo.estado import Estado
from ecocity.nucleo.estradas import procurar_estrada
from ecocity.nucleo.mapa import Casa, distancia
from ecocity.nucleo.simulacao import receita

# Escritos aqui de propósito, iguais aos do plano (secção 4.4).
POLUENTES = {"industria", "central_gasoleo"}
SENSIVEIS = {"habitacao", "escola"}
LONGE = 3
PERTO = {"escola": 5, "clinica": 6}
COLUNAS_ETA = {7, 8, 11, 12}  # a 2 casas ou menos do rio, que ocupa as colunas 9 e 10


def _dinheiro(estado: Estado, jogador: int, edificios: int) -> int:
    return estado.cidades[jogador].saldo + (edificios - 1) * receita(estado, jogador)


def _estrada(estado: Estado, jogador: int, casa: Casa) -> list[Casa] | None:
    caminho = procurar_estrada(estado, jogador, casa).caminho
    return None if caminho is None else [c for c in caminho[1:] if c not in estado.estradas]


def erros(estado: Estado, jogador: int, tipos: list[str], casas: list[Casa]) -> list[str]:
    """Verifica um plano regra a regra. Lista vazia: o plano está certo."""
    falhas, gasto = [], 0
    ruas = [_estrada(estado, jogador, casa) for casa in casas]
    meus = estado.do_jogador(jogador)
    todos = [(casa, e.tipo) for casa, e in estado.edificios.items()]
    novos = list(zip(casas, tipos, strict=True))
    habitacoes = [c for c, t in [*meus, *novos] if t == "habitacao"]
    for i, (casa, tipo) in enumerate(novos):
        if not estado.livre(casa) or not estado.regras.mapa.pode_construir(jogador, casa):
            falhas.append(f"{tipo}: não se pode construir em {casa}")
        if ruas[i] is None:
            falhas.append(f"{tipo}: sem estrada")
            continue
        gasto += estado.regras.edificios[tipo].custo + 5 * len(ruas[i])
        outros = novos[:i] + novos[i + 1 :]
        if any(casa == c for c, _ in outros) or any(c in ruas[i] for c, _ in outros):
            falhas.append(f"{tipo}: casa ou estrada por cima de outro edifício")
        for c, t in todos + outros:
            if tipo in POLUENTES and t in SENSIVEIS or tipo in SENSIVEIS and t in POLUENTES:
                if distancia(casa, c) < LONGE:
                    falhas.append(f"{tipo}: perto demais de {t}")
        if tipo in PERTO and all(distancia(casa, h) > PERTO[tipo] for h in habitacoes):
            falhas.append(f"{tipo}: sem habitação perto")
        if tipo == "eta" and casa[0] not in COLUNAS_ETA:
            falhas.append("eta: longe do rio")
    if gasto > _dinheiro(estado, jogador, len(tipos)):
        falhas.append("falta dinheiro")
    return falhas


def resolver_com_ortools(
    estado: Estado, jogador: int, tipos: list[str], longe: int = LONGE
) -> list[Casa] | None:
    """O mesmo problema com variáveis de 0 ou 1: o edifício ``i`` fica na casa ``c``?"""
    ruas = {
        casa: rua
        for casa in estado.regras.mapa.terreno_de(jogador)
        if estado.livre(casa) and (rua := _estrada(estado, jogador, casa)) is not None
    }
    habitacoes = [c for c, t in estado.do_jogador(jogador) if t == "habitacao"]
    modelo = cp_model.CpModel()
    x = {(i, c): modelo.new_bool_var(f"{i}{c}") for i in range(len(tipos)) for c in ruas}
    for i in range(len(tipos)):
        modelo.add_exactly_one(x[i, c] for c in ruas)
    for c, rua in ruas.items():
        modelo.add_at_most_one(x[i, c] for i in range(len(tipos)))
        for i in range(len(tipos)):
            for d in rua:  # ninguém fica em cima da rua de outro
                modelo.add_at_most_one([x[i, c], *(x[j, d] for j in range(len(tipos)) if j != i)])

    for i, tipo in enumerate(tipos):
        for c in ruas:
            if tipo == "eta" and c[0] not in COLUNAS_ETA:
                modelo.add(x[i, c] == 0)
            if tipo in POLUENTES | SENSIVEIS:
                inimigos = SENSIVEIS if tipo in POLUENTES else POLUENTES
                if any(e.tipo in inimigos and distancia(c, d) < longe
                       for d, e in estado.edificios.items()):  # fmt: skip
                    modelo.add(x[i, c] == 0)
                for j, outro in enumerate(tipos):
                    if outro in inimigos:
                        perto = [x[j, d] for d in ruas if distancia(c, d) < longe]
                        modelo.add_at_most_one([x[i, c], *perto])
            if tipo in PERTO and all(distancia(c, h) > PERTO[tipo] for h in habitacoes):
                servem = [
                    x[j, d]
                    for j, outro in enumerate(tipos)
                    if outro == "habitacao"
                    for d in ruas
                    if distancia(c, d) <= PERTO[tipo]
                ]
                modelo.add_bool_or([x[i, c].negated(), *servem])
    precos = {(i, c): estado.regras.edificios[tipos[i]].custo + 5 * len(ruas[c]) for i, c in x}
    modelo.add(sum(precos[k] * v for k, v in x.items()) <= _dinheiro(estado, jogador, len(tipos)))

    juiz = cp_model.CpSolver()
    juiz.parameters.num_workers = 1
    situacao = juiz.solve(modelo)
    if situacao == cp_model.INFEASIBLE:
        return None
    if situacao not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        raise RuntimeError(f"O OR-Tools não decidiu: {juiz.status_name(situacao)}")
    return [next(c for c in ruas if juiz.value(x[i, c])) for i in range(len(tipos))]
