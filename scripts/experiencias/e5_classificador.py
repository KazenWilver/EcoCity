"""E5: os três modelos do estilo contra uma referência, com os dados guardados em ``dados/``."""

import numpy as np
import pandas as pd

from ecocity.aprendizagem import dados as exemplos_do_jogo
from ecocity.aprendizagem.dados import TESTE, TESTE_NOVO
from ecocity.aprendizagem.modelo import ARVORE
from ecocity.aprendizagem.treino import MLP, REFERENCIA, REGRESSAO, SEMENTE, treinar
from ecocity.nucleo.regras import carregar_regras
from scripts.experiencias.comum import (
    AZUL,
    LARANJA,
    TINTA,
    VERDE,
    Tabela,
    com_sinal,
    eixo_com_virgulas,
    intervalo_por_sorteio,
    linha_com_margem,
    nova_figura,
    numero,
    referencia,
)

PERGUNTA = "Que modelo classifica melhor o estilo do jogador?"
CASOS = 480  # partidas de cada conjunto de teste, no máximo
META = 0.80
NOMES = {
    REGRESSAO: "Regressão logística",
    ARVORE: "Árvore de decisão",
    MLP: "MLP",
    REFERENCIA: "Referência",
}
CORES = {REGRESSAO: AZUL, ARVORE: LARANJA, MLP: VERDE}
CONJUNTOS = {TESTE_NOVO: "família nova", TESTE: "famílias conhecidas"}
ESTILOS = {
    "industrialista": "Industrialista",
    "ecologista": "Ecologista",
    "social": "Social",
    "equilibrado": "Equilibrado",
}


def medir(casos: int, grupo) -> list[dict]:
    """A resposta de cada modelo a cada exemplo de teste. O treino usa sempre tudo."""
    exemplos = exemplos_do_jogo.ler()
    treino = treinar(exemplos, list(carregar_regras()["estilos"]))
    linhas = []
    for conjunto in CONJUNTOS:
        deste = [e for e in exemplos if e.conjunto == conjunto]
        partidas = sorted({e.partida for e in deste})[:casos]
        deste = [e for e in deste if e.partida <= partidas[-1]]
        entradas = np.array([e.entradas for e in deste])
        for nome in NOMES:
            respostas = treino.modelos[nome].predict(entradas)
            linhas += [
                {
                    "conjunto": conjunto,
                    "partida": e.partida,
                    "turno": e.turno,
                    "modelo": nome,
                    "escolhido": int(nome == treino.ficha["escolhido"]),
                    "verdade": e.estilo,
                    "resposta": resposta,
                }
                for e, resposta in zip(deste, respostas, strict=True)
            ]
    return linhas


def f1_macro(verdade: np.ndarray, resposta: np.ndarray) -> float:
    """A média do F1 dos quatro estilos, dados pelo seu número de ordem em ``ESTILOS``.

    Feito à mão para se poder repetir mil vezes por célula. Um teste compara com o scikit-learn.
    """
    quantos = len(ESTILOS)
    certos = np.bincount(verdade[verdade == resposta], minlength=quantos)
    ditos_e_reais = np.bincount(verdade, minlength=quantos) + np.bincount(
        resposta, minlength=quantos
    )
    return float(np.mean(2 * certos / np.maximum(1, ditos_e_reais)))


def _em_numeros(estilos: pd.Series) -> pd.Series:
    return estilos.map({estilo: i for i, estilo in enumerate(ESTILOS)}).astype(int)


def _f1(dados: pd.DataFrame) -> tuple[float, float, float]:
    colunas = ["verdade", "resposta"]
    dados = dados.assign(**{coluna: _em_numeros(dados[coluna]) for coluna in colunas})
    limites = intervalo_por_sorteio(dados, "partida", colunas, f1_macro)
    return f1_macro(*(dados[c].to_numpy() for c in colunas)), *limites


def _diferenca(dados: pd.DataFrame, modelo: str, outro: str) -> tuple[float, float, float]:
    """Quanto o primeiro modelo faz a mais do que o outro, nas mesmas partidas."""
    lado_a_lado = dados.pivot(index=["partida", "verdade"], columns="modelo", values="resposta")

    def conta(verdade, uma, outra) -> float:
        return f1_macro(verdade, uma) - f1_macro(verdade, outra)

    lado_a_lado, colunas = lado_a_lado.reset_index(), ["verdade", modelo, outro]
    lado_a_lado[colunas] = lado_a_lado[colunas].apply(_em_numeros)
    limites = intervalo_por_sorteio(lado_a_lado, "partida", colunas, conta)
    return conta(*(lado_a_lado[c].to_numpy() for c in colunas)), *limites


def _escolhido(dados: pd.DataFrame) -> str:
    return dados.loc[dados["escolhido"] == 1, "modelo"].iloc[0]


def metodo(dados: pd.DataFrame) -> str:
    quantas = {c: d["partida"].nunique() for c, d in dados.groupby("conjunto")}
    return (
        f"Treino com semente {SEMENTE}. Teste com {quantas[TESTE_NOVO]} partidas de uma família "
        f"de jogadores que o treino nunca viu e {quantas[TESTE]} de famílias conhecidas. O "
        "intervalo do F1 macro vem de 1000 sorteios das partidas de teste. Não conta a sorte do "
        "treino, que se fez uma vez. Escolhe-se quem melhor prevê uma família deixada de fora do "
        f"treino: ganhou {NOMES[_escolhido(dados)]}."
    )


def tabelas(dados: pd.DataFrame) -> list[Tabela]:
    turnos, resultado = sorted(dados["turno"].unique()), []
    for conjunto, titulo in CONJUNTOS.items():
        linhas = []
        for modelo, nome in NOMES.items():
            d = dados[(dados["conjunto"] == conjunto) & (dados["modelo"] == modelo)]
            contas = [_f1(d[d["turno"] == turno]) for turno in turnos]
            celulas = [f"{numero(f, 2)} ({numero(b, 2)} a {numero(a, 2)})" for f, b, a in contas]
            linhas.append([nome, *celulas])
        colunas = ["Modelo", *(f"Turno {turno}" for turno in turnos)]
        resultado.append(Tabela(f"F1 macro, {titulo}", colunas, linhas))

    escolhido, linhas = _escolhido(dados), []
    a_meio = dados[(dados["conjunto"] == TESTE_NOVO) & (dados["turno"] == 10)]
    for outro in NOMES:
        if outro != escolhido:
            centro, baixo, alto = _diferenca(a_meio, escolhido, outro)
            certo = "sim" if baixo > 0 or alto < 0 else "não"
            limites = f"{com_sinal(baixo, 3)} a {com_sinal(alto, 3)}"
            linhas.append([NOMES[outro], com_sinal(centro, 3), limites, certo])
    colunas = ["Contra", "Diferença de F1", "Intervalo", "Há diferença?"]
    titulo = f"{NOMES[escolhido]} contra os outros, turno 10, família nova"
    return [*resultado, Tabela(titulo, colunas, linhas)]


def figuras(dados: pd.DataFrame) -> dict:
    novos = dados[dados["conjunto"] == TESTE_NOVO]
    f_da_referencia = _f1(novos[(novos["modelo"] == REFERENCIA) & (novos["turno"] == 10)])[0]
    figura, curva, matriz = nova_figura(
        "E5. Reconhecer o estilo de jogadores que o treino nunca viu",
        f"F1 macro por turno (a referência fica em {numero(f_da_referencia, 2)})",
        f"{NOMES[_escolhido(dados)]}, turno 10: partidas",
        altura=4.0,
        width_ratios=[1.15, 1],
    )
    turnos = sorted(dados["turno"].unique())
    for desvio, modelo in zip((-0.35, 0, 0.35), CORES, strict=True):
        contas = [
            _f1(novos[(novos["modelo"] == modelo) & (novos["turno"] == turno)]) for turno in turnos
        ]
        centros, baixos, altos = np.array(contas).T
        folgas = [centros - baixos, altos - centros]
        x = [turno + desvio for turno in turnos]
        linha_com_margem(curva, x, centros, folgas, CORES[modelo], NOMES[modelo])
    referencia(curva, META, f"Meta: {numero(META, 2)}", lugar=0.4)
    curva.set(xticks=turnos, yticks=(0.6, 0.7, 0.8, 0.9), ylim=(0.6, 0.9), xlabel="Turno")
    eixo_com_virgulas(curva.yaxis)
    curva.grid(axis="x", visible=False)
    curva.legend(loc="lower right")

    d = novos[(novos["escolhido"] == 1) & (novos["turno"] == 10)]
    contagem = pd.crosstab(d["verdade"], d["resposta"]).reindex(
        index=list(ESTILOS), columns=list(ESTILOS), fill_value=0
    )
    matriz.imshow(contagem, cmap="Blues", vmin=0, vmax=contagem.to_numpy().max() * 1.15)
    for (y, x), n in np.ndenumerate(contagem.to_numpy()):
        cor = "white" if n > 0.6 * contagem.to_numpy().max() else TINTA
        matriz.text(x, y, str(n), ha="center", va="center", color=cor)
    nomes = list(ESTILOS.values())
    matriz.set_xticks(range(4), nomes, rotation=25, ha="right", rotation_mode="anchor")
    matriz.set_yticks(range(4), nomes)
    matriz.set(xlabel="Resposta do modelo", ylabel="Estilo verdadeiro")
    matriz.grid(visible=False)
    matriz.spines[:].set_visible(False)
    return {"": (figura, "F1 dos modelos por turno e matriz de confusão")}
