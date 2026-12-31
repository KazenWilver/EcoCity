"""As contas das experiências e a garantia de que as tabelas publicadas vêm das medições."""

import numpy as np
import pandas as pd
import pytest
from sklearn.metrics import f1_score

from ecocity.configuracao import RAIZ
from scripts.experiencias import __main__ as comando
from scripts.experiencias.comum import (
    Tabela,
    com_sinal,
    intervalo_por_sorteio,
    media,
    numero,
)
from scripts.experiencias.e5_classificador import ESTILOS, f1_macro

RESULTADOS = RAIZ / "docs" / "resultados"


def test_numeros_em_portugues():
    assert numero(20_000, 0) == "20 000"
    assert numero(-3.14159, 2) == "−3,14"
    assert numero(-0.001) == "0,0"
    assert com_sinal(2.5) == "+2,5"


def test_margem_de_uma_media_conhecida():
    centro, margem = media(pd.Series([1.0, 2, 3, 4, 5]))
    assert centro == 3
    assert margem == pytest.approx(1.96 * 1.5811388 / 5**0.5)


def test_casos_iguais_da_mesma_cidade_nao_encolhem_a_margem():
    """Repetir dez vezes a mesma cidade não dá mais certeza."""
    por_cidade = pd.Series([1.0, 2, 3, 4, 5])
    repetidas = por_cidade.repeat(10).reset_index(drop=True)
    cidades = pd.Series(range(5)).repeat(10).reset_index(drop=True)
    assert media(repetidas, cidades) == pytest.approx(media(por_cidade))
    assert media(repetidas)[1] < media(por_cidade)[1] / 2


def test_o_sorteio_concorda_com_a_formula():
    valores = np.random.default_rng(3).normal(50, 10, 400)
    dados = pd.DataFrame({"caso": range(400), "valor": valores})
    baixo, alto = intervalo_por_sorteio(dados, "caso", ["valor"], np.mean)
    centro, margem = media(dados["valor"])
    assert baixo == pytest.approx(centro - margem, abs=0.2)
    assert alto == pytest.approx(centro + margem, abs=0.2)


def test_f1_macro_igual_ao_do_scikit_learn():
    acaso, estilos = np.random.default_rng(5), range(len(ESTILOS))
    for _ in range(20):
        verdade, resposta = acaso.integers(len(ESTILOS), size=(2, 60))
        certo = f1_score(verdade, resposta, labels=list(estilos), average="macro", zero_division=0)
        assert f1_macro(verdade, resposta) == pytest.approx(certo)


def test_f1_macro_com_um_estilo_que_ninguem_disse():
    verdade = np.arange(4)
    assert f1_macro(verdade, np.zeros(4, dtype=int)) == pytest.approx(0.4 / 4)


def test_tabela_em_markdown():
    texto = Tabela("Título", ["A", "B"], [["x", "1"]], "Nota.").em_markdown()
    assert texto == "**Título**\n\n| A | B |\n|---|--:|\n| x | 1 |\n\nNota."


def test_o_comando_mede_e_escreve(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(comando, "RAPIDO", tmp_path)
    comando.main(["e1", "--rapido", "--processos", "1"])
    texto = (tmp_path / "RESULTADOS.md").read_text(encoding="utf-8")
    assert "## E1." in texto and "## E2." not in texto
    assert (tmp_path / "figuras" / "e1_caminhos.png").stat().st_size > 10_000
    medidas = pd.read_csv(tmp_path / "dados" / "e1_caminhos.csv")
    assert medidas.groupby("estrada").size().eq(5).all()


def test_o_comando_recusa_uma_experiencia_desconhecida():
    with pytest.raises(SystemExit):
        comando.main(["e9"])


@pytest.mark.parametrize("id_", comando.EXPERIENCIAS)
def test_as_tabelas_publicadas_vem_das_medicoes(id_):
    """Ninguém mudou um número à mão, nem mediu outra vez sem refazer as tabelas."""
    publicado = (RESULTADOS / "RESULTADOS.md").read_text(encoding="utf-8")
    modulo = comando._modulo(id_)
    dados = pd.read_csv(RESULTADOS / "dados" / f"{comando.EXPERIENCIAS[id_]}.csv")
    assert modulo.metodo(dados) in publicado
    for tabela in modulo.tabelas(dados):
        assert tabela.em_markdown() in publicado


def test_os_dois_algoritmos_optimos_nunca_pagam_a_mais():
    dados = pd.read_csv(RESULTADOS / "dados" / "e1_caminhos.csv")
    optimas = dados.groupby("algoritmo")["optima"].mean()
    assert optimas["ucs"] == optimas["a_estrela"] == 1


def test_os_cortes_nao_mudam_o_valor():
    dados = pd.read_csv(RESULTADOS / "dados" / "e3_cortes.csv")
    lados = dados.pivot(index=["cidade", "jogadas"], columns="cortes", values="valor")
    assert np.allclose(lados[0], lados[1], atol=1e-3)
