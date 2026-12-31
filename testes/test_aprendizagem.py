"""Os dados, o treino e o modelo guardado."""

import json
from collections import Counter, defaultdict

import numpy as np
import pytest
from sklearn.metrics import f1_score

from ecocity.agentes.estilos import FAMILIAS
from ecocity.aprendizagem import dados, treino
from ecocity.aprendizagem.historico import AREA_DE, ENTRADAS, GOSTOS, Historico
from ecocity.aprendizagem.modelo import FICHEIRO, NA_DUVIDA, EstiloPrevisto, Modelo, carregar_modelo
from ecocity.logica.conhecimento import carregar_base
from ecocity.nucleo.accoes import Construir, Demolir, Poupar, accoes_legais, aplicar_accao
from ecocity.nucleo.cenario import cenario_sorteado
from testes.fabrica import INICIAL, REGRAS

BASE = carregar_base(REGRAS)
ESTILOS = list(REGRAS["estilos"])


@pytest.fixture(scope="module")
def exemplos():
    return dados.ler()


@pytest.fixture(scope="module")
def modelo():
    return carregar_modelo()


def test_nenhuma_partida_esta_em_dois_conjuntos(exemplos):
    conjuntos = defaultdict(set)
    for e in exemplos:
        conjuntos[e.partida].add(e.conjunto)
    assert all(len(c) == 1 for c in conjuntos.values())
    assert {c for cs in conjuntos.values() for c in cs} == set(dados.NUMEROS)


def test_a_familia_nova_so_aparece_no_teste_novo(exemplos):
    assert {e.familia for e in exemplos if e.conjunto == dados.TESTE_NOVO} == {dados.NOVA}
    outras = {e.familia for e in exemplos if e.conjunto != dados.TESTE_NOVO}
    assert outras == set(dados.CONHECIDAS)


def test_os_estilos_estao_em_partes_iguais(exemplos):
    for conjunto in dados.NUMEROS:
        conta = Counter(e.estilo for e in exemplos if e.conjunto == conjunto and e.turno == 5)
        assert set(conta) == set(ESTILOS)
        assert max(conta.values()) - min(conta.values()) <= 0.05 * conta.total()


@pytest.mark.parametrize("numero", [20000, 20005, 20008, 23001, 28003, 29001])
def test_uma_partida_gera_sempre_os_exemplos_guardados(exemplos, numero):
    feitos, _ = dados.jogar_partida(REGRAS, BASE, numero)
    guardados = [e for e in exemplos if e.partida == numero]
    assert [e.turno for e in feitos] == [e.turno for e in guardados] != []
    for feito, guardado in zip(feitos, guardados, strict=True):
        assert (feito.familia, feito.estilo) == (guardado.familia, guardado.estilo)
        # O ficheiro guarda 6 algarismos.
        assert feito.entradas == pytest.approx(guardado.entradas, rel=1e-5)


def test_guardar_e_ler_devolvem_o_mesmo(exemplos, tmp_path):
    dados.guardar(exemplos[:20], tmp_path / "e.csv")
    assert dados.ler(tmp_path / "e.csv") == exemplos[:20]


@pytest.mark.parametrize("familia", FAMILIAS)
@pytest.mark.parametrize("estilo", ESTILOS)
def test_jogadores_de_estilo_so_fazem_jogadas_permitidas(familia, estilo):
    jogador, estado = FAMILIAS[familia](estilo, BASE, "x"), cenario_sorteado(REGRAS, 3)
    for _ in range(12):
        accao = jogador.escolher(estado)
        assert accao in accoes_legais(estado)
        estado = aplicar_accao(aplicar_accao(estado, accao), Poupar())


# O histórico


def _observar(accoes, jogador=0):
    historico, estado = Historico(jogador, BASE), INICIAL
    for accao in accoes:
        depois = aplicar_accao(estado, accao)
        historico.observar(estado, accao, depois)
        estado = depois
    return dict(zip(ENTRADAS, historico.entradas, strict=True)), historico


def test_historico_conta_so_as_jogadas_da_sua_cidade():
    accoes = [
        Construir("habitacao", (6, 5)), Construir("industria", (13, 5)),
        Construir("parque", (5, 5)), Poupar(),
        Demolir((5, 5)), Poupar(),
        Poupar(), Poupar(),
    ]  # fmt: skip
    entradas, historico = _observar(accoes)
    assert historico.turnos == 4
    for nome in ("habitacao", "verde", "demolir", "poupar"):
        assert entradas[f"jogadas_{nome}"] == 0.25
    assert sum(v for n, v in entradas.items() if n.startswith("jogadas_")) == 1
    assert entradas["poluicao_media"] == 0
    assert _observar(accoes, jogador=1)[0]["poluicao_media"] == 6


def test_so_conta_como_gosto_o_que_o_conselheiro_nao_pedia():
    """Sem luz, o Willfredy pede uma fonte de energia. Ninguém pede uma reciclagem."""
    casa = Construir("habitacao", (6, 5))
    pedido, _ = _observar([casa, Poupar(), Construir("parque_solar", (5, 5)), Poupar()])
    gosto, _ = _observar([casa, Poupar(), Construir("reciclagem", (5, 5)), Poupar()])
    assert pedido["por_gosto_ambiente"] == 0
    assert gosto["por_gosto_ambiente"] == 0.5


def test_todos_os_edificios_tem_area_e_os_gostos_existem():
    assert set(AREA_DE) == set(REGRAS.edificios)
    assert {a for areas in GOSTOS.values() for a in areas} <= set(AREA_DE.values())


# O modelo


def test_o_modelo_guardado_reproduz_as_metricas_guardadas(exemplos, modelo):
    """As contas são as do jogo, sem scikit-learn. O resto confirma-se com ``treinar``."""
    ficha = modelo.dados
    assert ficha["dados"] == treino.impressao_digital(dados.FICHEIRO)
    for conjunto in (dados.TESTE, dados.TESTE_NOVO):
        for turno in ficha["registos"]:
            quais = [e for e in exemplos if e.conjunto == conjunto and e.turno == turno]
            partes = [modelo.probabilidades(e.entradas) for e in quais]
            respostas = [EstiloPrevisto(p, turno, modelo.duvida).estilo for p in partes]
            f1 = f1_score([e.estilo for e in quais], respostas, average="macro")
            guardado = ficha["resultados"][modelo.tipo][conjunto][str(turno)]["f1"]
            assert f1 == pytest.approx(guardado, abs=0.003)


def test_o_modelo_ganha_a_referencia_por_muito(modelo):
    resultados = modelo.dados["resultados"]
    f1 = resultados[modelo.tipo][dados.TESTE_NOVO]["10"]["f1"]
    referencia = resultados[treino.REFERENCIA][dados.TESTE_NOVO]["10"]["f1"]
    assert f1 >= 0.75
    assert f1 >= referencia + 0.20


@pytest.mark.parametrize("nome", treino.SIMPLICIDADE)
def test_as_nossas_contas_sao_as_do_scikit_learn(exemplos, modelo, nome):
    conjuntos = treino.separar(exemplos[::4])
    aprendiz = list(treino._hipoteses(nome).values())[1]
    aprendiz.fit(conjuntos[dados.TREINO].x, conjuntos[dados.TREINO].y)
    parametros = treino.extrair(nome, aprendiz, ESTILOS)
    nosso = Modelo(modelo.dados | {"escolhido": nome, "parametros": parametros})
    x = conjuntos[dados.TESTE].x[:60]
    ordem = [list(aprendiz.classes_).index(e) for e in ESTILOS]
    nossas = [list(nosso.probabilidades(linha.tolist()).values()) for linha in x]
    assert np.allclose(nossas, aprendiz.predict_proba(x)[:, ordem], atol=1e-3)


def test_na_duvida_a_resposta_e_equilibrado():
    partes = {"industrialista": 0.44, "ecologista": 0.2, "social": 0.2, "equilibrado": 0.16}
    assert EstiloPrevisto(partes, 5, treino.DUVIDA).estilo == NA_DUVIDA
    assert EstiloPrevisto(partes, 5).estilo == "industrialista"
    assert NA_DUVIDA in ESTILOS and REGRAS["estilos"][NA_DUVIDA]["favoritos"] == []


def test_em_caso_de_empate_ganha_o_mais_simples():
    assert treino.escolher({"arvore": 0.79, "regressao": 0.80, "mlp": 0.80}) == "arvore"
    assert treino.escolher({"arvore": 0.70, "regressao": 0.79, "mlp": 0.80}) == "regressao"
    assert treino.escolher({"arvore": 0.70, "regressao": 0.75, "mlp": 0.80}) == "mlp"


def test_antes_do_primeiro_registo_nao_ha_previsao(modelo):
    historico = Historico(0, BASE)
    estado = INICIAL
    for turno in range(1, 7):
        for accao in (Poupar(), Poupar()):
            depois = aplicar_accao(estado, accao)
            historico.observar(estado, accao, depois)
            estado = depois
        previsto = modelo.prever(historico)
        assert (previsto is None) == (turno < 5)
    assert previsto.turno == 6
    assert sum(previsto.probabilidades.values()) == pytest.approx(1)


def test_explicar_aponta_a_entrada_que_mudou(modelo):
    normais = modelo.dados["normais"]
    entradas = list(normais)
    entradas[ENTRADAS.index("jogadas_poluentes")] = 0.6
    probabilidades = modelo.probabilidades(entradas)
    assert max(probabilidades, key=probabilidades.get) == "industrialista"
    (sinal,) = modelo.explicar(entradas, 1)
    assert sinal.entrada == "jogadas_poluentes"
    assert sinal.peso > 0


@pytest.mark.parametrize("estrago", ["falta", "texto", "versao", "entradas", "parametros"])
def test_sem_um_modelo_bom_devolve_nada(tmp_path, estrago):
    ficheiro = tmp_path / "estilo.json"
    ficha = json.loads(FICHEIRO.read_text(encoding="utf-8"))
    if estrago == "versao":
        ficha["versao"] = 0
    elif estrago == "entradas":
        ficha["entradas"] = ficha["entradas"][1:]
    elif estrago == "parametros":
        ficha["parametros"] = {}
    if estrago != "falta":
        ficheiro.write_text("{" if estrago == "texto" else json.dumps(ficha), encoding="utf-8")
    assert carregar_modelo(ficheiro) is None
