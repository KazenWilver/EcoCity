"""Treina a árvore, a regressão logística e o MLP, e escolhe um. Só aqui se usa o scikit-learn."""

import hashlib
import warnings
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from sklearn.dummy import DummyClassifier
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

from ecocity.aprendizagem.dados import TESTE, TESTE_NOVO, TREINO, VALIDACAO, Exemplo
from ecocity.aprendizagem.historico import ENTRADAS
from ecocity.aprendizagem.modelo import ARVORE, VERSAO

SEMENTE = 16
REGRESSAO, MLP, REFERENCIA = "regressao", "mlp", "referencia"
# Do mais simples para o mais complexo. A ordem desempata.
SIMPLICIDADE = (ARVORE, REGRESSAO, MLP)
EMPATE = 0.02  # diferença de F1 que não paga um modelo mais complexo
CASAS = 4  # das métricas guardadas


def _hipoteses(nome: str) -> dict[str, object]:
    """As variantes de cada modelo. Escolhe-se entre elas com a validação."""
    if nome == ARVORE:
        return {
            f"profundidade {p}": DecisionTreeClassifier(
                max_depth=p, min_samples_leaf=15, random_state=SEMENTE
            )
            for p in (3, 4, 5, 6, 8)
        }
    if nome == REGRESSAO:
        return {
            f"alfa {a:g}": make_pipeline(
                StandardScaler(), LogisticRegression(alpha=a, max_iter=2000)
            )
            for a in (100.0, 10.0, 1.0, 0.1)
        }
    return {
        f"{n} neurónios, alfa {a}": make_pipeline(
            StandardScaler(),
            MLPClassifier((n,), alpha=a, max_iter=300, random_state=SEMENTE),
        )
        for n in (8, 16)
        for a in (0.1, 1.0)
    }


@dataclass
class Conjunto:
    x: np.ndarray
    y: np.ndarray
    turnos: np.ndarray


def separar(exemplos: list[Exemplo]) -> dict[str, Conjunto]:
    conjuntos = {}
    for nome in (TREINO, VALIDACAO, TESTE, TESTE_NOVO):
        deste = [e for e in exemplos if e.conjunto == nome]
        conjuntos[nome] = Conjunto(
            np.array([e.entradas for e in deste]),
            np.array([e.estilo for e in deste]),
            np.array([e.turno for e in deste]),
        )
    return conjuntos


def _f1(verdade, resposta, estilos: list[str]) -> float:
    return float(f1_score(verdade, resposta, labels=estilos, average="macro", zero_division=0))


def medir(modelo, conjunto: Conjunto, estilos: list[str]) -> dict:
    """F1 macro e acertos, por turno e no total."""
    respostas, medidas = modelo.predict(conjunto.x), {}
    for turno in (*np.unique(conjunto.turnos).tolist(), "todos"):
        quais = conjunto.turnos == turno if turno != "todos" else slice(None)
        verdade, resposta = conjunto.y[quais], respostas[quais]
        medidas[str(turno)] = {
            "f1": round(_f1(verdade, resposta, estilos), CASAS),
            "acertos": round(float(accuracy_score(verdade, resposta)), CASAS),
            "exemplos": len(verdade),
        }
    return medidas


def escolher(validacao: dict[str, float]) -> str:
    """O mais simples dos que ficam a menos de ``EMPATE`` do melhor F1 na validação."""
    melhor = max(validacao.values())
    return next(nome for nome in SIMPLICIDADE if validacao[nome] > melhor - EMPATE)


def _numeros(valores) -> list:
    return np.round(valores, 6).tolist()


def extrair(nome: str, modelo, estilos: list[str]) -> list | dict:
    """Os números do modelo, no formato que ``modelo.py`` sabe ler."""
    ordem = [list(modelo.classes_).index(e) for e in estilos]
    if nome == ARVORE:
        arvore, nos = modelo.tree_, []
        for i in range(arvore.node_count):
            if arvore.children_left[i] < 0:
                contagem = arvore.value[i][0][ordem]
                nos.append({"probabilidades": _numeros(contagem / contagem.sum())})
            else:
                nos.append(
                    {
                        "entrada": ENTRADAS[arvore.feature[i]],
                        "limite": round(float(arvore.threshold[i]), 6),
                        "sim": int(arvore.children_left[i]),
                        "nao": int(arvore.children_right[i]),
                    }
                )
        return nos
    escala, rede = modelo[0], modelo[-1]
    if nome == REGRESSAO:
        camadas = [(rede.coef_[ordem], rede.intercept_[ordem])]
    else:
        camadas = [(p.T, v) for p, v in zip(rede.coefs_, rede.intercepts_, strict=True)]
        pesos, vieses = camadas[-1]
        camadas[-1] = pesos[ordem], vieses[ordem]
    return {
        "medias": _numeros(escala.mean_),
        "desvios": _numeros(escala.scale_),
        "camadas": [{"pesos": _numeros(p), "vieses": _numeros(v)} for p, v in camadas],
    }


def impressao_digital(ficheiro: Path) -> str:
    """Muda se um só algarismo dos dados mudar. As mudanças de linha não contam."""
    conteudo = ficheiro.read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(conteudo).hexdigest()[:16]


@dataclass
class Treino:
    """Tudo o que saiu do treino. ``ficha`` é o que se guarda."""

    ficha: dict
    modelos: dict[str, object]


def treinar(exemplos: list[Exemplo], estilos: list[str], digital: str = "") -> Treino:
    conjuntos = separar(exemplos)
    treino, validacao = conjuntos[TREINO], conjuntos[VALIDACAO]
    modelos, na_validacao, resultados = {}, {}, {}
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", ConvergenceWarning)
        for nome in SIMPLICIDADE:
            notas = {}
            for variante, modelo in _hipoteses(nome).items():
                modelo.fit(treino.x, treino.y)
                notas[variante] = _f1(validacao.y, modelo.predict(validacao.x), estilos), modelo
            variante = max(notas, key=lambda v: notas[v][0])
            na_validacao[nome], modelos[nome] = notas[variante]
            resultados[nome] = {"variante": variante}
    modelos[REFERENCIA] = DummyClassifier(strategy="most_frequent").fit(treino.x, treino.y)
    resultados[REFERENCIA] = {"variante": "o estilo mais comum"}
    escolhido = escolher(na_validacao)
    for nome, modelo in modelos.items():
        for conjunto in (TREINO, VALIDACAO, TESTE, TESTE_NOVO):
            resultados[nome][conjunto] = medir(modelo, conjuntos[conjunto], estilos)

    novo = conjuntos[TESTE_NOVO]
    a_meio = novo.turnos == 10
    respostas = modelos[escolhido].predict(novo.x[a_meio])
    ficha = {
        "versao": VERSAO,
        "semente": SEMENTE,
        "dados": digital,
        "escolhido": escolhido,
        "estilos": estilos,
        "registos": sorted(set(treino.turnos.tolist())),
        "entradas": list(ENTRADAS),
        "normais": _numeros(treino.x.mean(axis=0)),
        "resultados": resultados,
        "confusao_turno_10": confusion_matrix(novo.y[a_meio], respostas, labels=estilos).tolist(),
        "parametros": extrair(escolhido, modelos[escolhido], estilos),
    }
    return Treino(ficha, modelos)
