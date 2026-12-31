"""O que acontece à cidade depois de os dois presidentes jogarem."""

from dataclasses import replace

from ecocity.agentes.cidadao import bairros
from ecocity.agentes.populacao import povoar, viver_dia
from ecocity.nucleo.ambiente import rio_seguinte
from ecocity.nucleo.estado import Cidade, Estado, Resultado
from ecocity.nucleo.indicadores import ids


def receita(estado: Estado, jogador: int) -> int:
    """Moedas ganhas (ou perdidas) num turno: impostos menos manutenção."""
    cidade = bairros(estado, jogador)
    economia = estado.regras["economia"]
    return (
        economia["imposto_por_morador"] * cidade.contas.moradores
        + economia["imposto_por_empregado"] * cidade.empregados
        - cidade.contas.manutencao
    )


def _cobrar(estado: Estado, jogador: int) -> Cidade:
    cidade = estado.cidades[jogador]
    saldo = cidade.saldo + receita(estado, jogador)
    negativos = cidade.turnos_negativos + 1 if saldo < 0 else 0
    return replace(cidade, saldo=saldo, turnos_negativos=negativos)


def _vencedor(a: float, b: float) -> int | None:
    return None if a == b else int(b > a)


def verificar_fim(estado: Estado) -> Resultado | None:
    """Resultado da partida, ou ``None`` se continua. A ordem das regras importa."""
    if estado.rio <= 0:
        return Resultado("O rio morreu", None)

    limite = estado.regras["economia"]["turnos_falencia"]
    faliu = [c.turnos_negativos >= limite for c in estado.cidades]
    if any(faliu):
        return Resultado("Falência", _vencedor(-faliu[0], -faliu[1]))

    if estado.turno >= estado.regras.turnos:
        # Uma casa decimal: o que se vê no ecrã é o que decide.
        return Resultado("Fim dos turnos", _vencedor(*(round(ids(estado, j), 1) for j in (0, 1))))
    return None


def viver_turno(estado: Estado) -> Estado:
    """Os cidadãos vivem o dia, cobram-se impostos, o rio muda e o turno fecha."""
    vivido = replace(
        estado,
        cidades=(_cobrar(estado, 0), _cobrar(estado, 1)),
        rio=rio_seguinte(estado),
        jogador=0,
    )
    for jogador in (0, 1):
        vivido = viver_dia(vivido, jogador)
    resultado = verificar_fim(vivido)
    if resultado:
        return replace(vivido, resultado=resultado)
    novo = replace(vivido, turno=estado.turno + 1)
    return povoar(povoar(novo, 0), 1)  # a procura cresceu
