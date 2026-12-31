"""Treina os três modelos, compara-os e confirma as métricas guardadas.

Uso: ``python -m scripts.treinar``. Com ``--guardar``, substitui ``modelos/estilo.json``.
"""

import argparse
import json
import sys
from collections.abc import Iterable
from pathlib import Path

from sklearn.tree import export_text

from ecocity.aprendizagem import dados
from ecocity.aprendizagem.historico import ENTRADAS
from ecocity.aprendizagem.modelo import FICHEIRO
from ecocity.aprendizagem.treino import (
    ARVORE,
    FAMILIA_DE_FORA,
    MLP,
    REFERENCIA,
    REGRESSAO,
    Treino,
    impressao_digital,
    treinar,
)
from ecocity.nucleo.regras import carregar_regras

NOMES = {
    ARVORE: "Árvore de decisão",
    REGRESSAO: "Regressão logística",
    MLP: "MLP",
    REFERENCIA: "Referência",
}
TITULOS = {
    dados.VALIDACAO: "Validação",
    dados.TESTE: "Teste, famílias conhecidas",
    dados.TESTE_NOVO: "Teste, família nova",
}


def _mostrar(treino: Treino) -> None:
    ficha = treino.ficha
    turnos = [*map(str, ficha["registos"]), "todos"]
    for conjunto, titulo in TITULOS.items():
        print(f"\n{titulo}: F1 macro por turno")
        print(" " * 22 + "".join(f"{t:>8}" for t in turnos))
        for nome, resultado in ficha["resultados"].items():
            notas = "".join(f"{resultado[conjunto][t]['f1']:8.2f}" for t in turnos)
            print(f"  {NOMES[nome]:20}{notas}   {resultado['variante']}")
    print("\nA prever uma família que ficou de fora do treino: F1 macro")
    for nome, resultado in ficha["resultados"].items():
        if FAMILIA_DE_FORA in resultado:
            print(f"  {NOMES[nome]:20}{resultado[FAMILIA_DE_FORA]:8.3f}")
    print(f"\nEscolhido: {NOMES[ficha['escolhido']]}")
    print("\nMatriz de confusão, família nova, turno 10 (linha: verdade; coluna: resposta)")
    print(" " * 16 + "".join(f"{e[:12]:>14}" for e in ficha["estilos"]))
    for estilo, linha in zip(ficha["estilos"], ficha["confusao_turno_10"], strict=True):
        print(f"  {estilo:14}" + "".join(f"{n:14}" for n in linha))


def main(argumentos: Iterable[str] | None = None) -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    leitor = argparse.ArgumentParser(description="Treina o classificador de estilo.")
    leitor.add_argument("--guardar", action="store_true", help="substitui o modelo do jogo")
    leitor.add_argument("--arvore", action="store_true", help="mostra as perguntas da árvore")
    leitor.add_argument("--ficheiro", type=Path, default=FICHEIRO)
    opcoes = leitor.parse_args(argumentos)
    exemplos = dados.ler()
    print(f"{len(exemplos)} exemplos de {len({e.partida for e in exemplos})} partidas")
    treino = treinar(
        exemplos, list(carregar_regras()["estilos"]), impressao_digital(dados.FICHEIRO)
    )
    _mostrar(treino)
    if opcoes.arvore:
        print("\n" + export_text(treino.modelos[ARVORE].modelo, feature_names=list(ENTRADAS)))
    if opcoes.guardar:
        opcoes.ficheiro.parent.mkdir(exist_ok=True)
        texto = json.dumps(treino.ficha, ensure_ascii=False, indent=1)
        opcoes.ficheiro.write_text(texto + "\n", encoding="utf-8", newline="\n")
        print(f"\nGuardado em {opcoes.ficheiro}")
    elif opcoes.ficheiro.exists():
        guardada = json.loads(opcoes.ficheiro.read_text(encoding="utf-8"))
        iguais = guardada["resultados"] == treino.ficha["resultados"]
        print("\nMétricas iguais às guardadas." if iguais else "\nATENÇÃO: métricas diferentes.")


if __name__ == "__main__":
    main()
