from copy import deepcopy

import pytest

from ecocity.configuracao import ErroConfiguracao, carregar
from ecocity.nucleo import regras

CAMPOS = {
    "nome", "custo", "manutencao", "energia", "agua", "moradores", "empregos", "poluicao",
    "rendimento",
}  # fmt: skip

# Cidade de referência da secção 3.3 do plano.
CIDADE = {
    "habitacao": 6, "comercio": 2, "industria": 1, "central_gasoleo": 1,
    "parque_solar": 2, "eta": 2, "parque": 2, "escola": 1, "clinica": 1,
    "paragem": 1, "reciclagem": 1,
}  # fmt: skip


def test_todos_os_edificios_tem_os_mesmos_campos():
    edificios = carregar("jogo")["edificios"]
    assert set(edificios) == set(CIDADE)
    for nome, dados in edificios.items():
        assert set(dados) == CAMPOS, nome


def test_zonas_do_mapa_somam_a_largura():
    mapa = carregar("jogo")["mapa"]
    soma = 2 * mapa["colunas_distrito"] + 2 * mapa["colunas_margem"] + mapa["colunas_rio"]
    assert soma == mapa["colunas"]


@pytest.mark.parametrize(
    ("campo", "esperado"),
    [("custo", 1710), ("energia", 5), ("agua", 6), ("moradores", 24), ("empregos", 31)],
)
def test_cidade_de_referencia_e_viavel(campo, esperado):
    edificios = carregar("jogo")["edificios"]
    assert sum(edificios[e][campo] * n for e, n in CIDADE.items()) == esperado


def test_parametros_de_ia_estao_nos_limites():
    ia = carregar("ia")
    assert ia["pesquisa"]["algoritmo"] in {"bfs", "dfs", "ucs", "gulosa", "a_estrela"}
    assert ia["pesquisa"]["peso_heuristica"] >= 0
    assert 0 < ia["qlearning"]["alfa"] <= 1
    assert 0 <= ia["qlearning"]["gama"] < 1


def test_ficheiro_em_falta_da_erro_claro(tmp_path):
    with pytest.raises(ErroConfiguracao, match="Falta o ficheiro"):
        carregar("jogo", tmp_path)


def test_toml_invalido_da_erro_claro(tmp_path):
    (tmp_path / "ia.toml").write_text("alfa = = 1", encoding="utf-8")
    with pytest.raises(ErroConfiguracao, match="tem um erro"):
        carregar("ia", tmp_path)


@pytest.mark.parametrize(
    ("campo", "valor", "motivo"),
    [
        ("algoritmo", "a*", "Usa: bfs, dfs, ucs, gulosa, a_estrela"),
        ("peso_heuristica", -1, "0 ou mais"),
        ("peso_heuristica", "5", "0 ou mais"),
    ],
)
def test_engano_na_pesquisa_da_erro_claro(monkeypatch, campo, valor, motivo):
    ia = {"pesquisa": {"algoritmo": "ucs", "peso_heuristica": 1.0, campo: valor}}
    monkeypatch.setattr(regras, "carregar", lambda nome: ia)
    with pytest.raises(ErroConfiguracao, match=motivo):
        regras.carregar_regras()


@pytest.mark.parametrize(
    ("mudar", "motivo"),
    [
        (lambda j: j["perfis"]["idoso"]["pesos"].update(servicos=0.9), "somar 1"),
        (lambda j: j["perfis"]["idoso"]["pesos"].pop("servicos"), "os pesos são"),
        (lambda j: j["perfis"]["idoso"]["destinos"].update(praia=1.0), "'praia'"),
        (lambda j: j["perfis"]["idoso"]["destinos"].update(parque=2.0), "de 0 a 1"),
        (lambda j: j["cidadaos"].update(chegada=["turista"]), "perfis que existem"),
        (lambda j: j["trajectos"].update(rua=0), "maiores que 0"),
        (lambda j: j.pop("perfis"), "incompleto"),
    ],
)
def test_engano_nos_cidadaos_da_erro_claro(monkeypatch, mudar, motivo):
    jogo = carregar("jogo")
    mudar(jogo)
    ficheiros = {"jogo": jogo, "ia": carregar("ia")}
    monkeypatch.setattr(regras, "carregar", ficheiros.get)
    with pytest.raises(ErroConfiguracao, match=motivo):
        regras.carregar_regras()


@pytest.mark.parametrize(
    ("campo", "valor", "motivo"),
    [
        ("mrv", "sim", "true ou false"),
        ("max_nos", 0, "1 ou mais"),
        ("distancia_poluentes", 2.5, "inteiro"),
        ("longe_de_poluentes", ["praia"], "'praia'"),
        ("perto_de_habitacao", ["industria"], "só aceita"),
        ("perto_de_habitacao", None, "tem de ser uma lista"),
    ],
)
def test_engano_no_csp_da_erro_claro(monkeypatch, campo, valor, motivo):
    ia = carregar("ia")
    ia["csp"][campo] = valor
    ficheiros = {"jogo": carregar("jogo"), "ia": ia}
    monkeypatch.setattr(regras, "carregar", ficheiros.get)
    with pytest.raises(ErroConfiguracao, match=motivo):
        regras.carregar_regras()


@pytest.mark.parametrize(
    ("campo", "valor", "motivo"),
    [
        ("ar_fraco", 120, "0 a 100"),
        ("poluicao_alta", "muita", "0 ou mais"),
        ("defice_grave", True, "0 a 1"),
        ("interesse", None, "0 a 1"),
    ],
)
def test_engano_na_logica_da_erro_claro(monkeypatch, campo, valor, motivo):
    ia = carregar("ia")
    ia["logica"][campo] = valor
    ficheiros = {"jogo": carregar("jogo"), "ia": ia}
    monkeypatch.setattr(regras, "carregar", ficheiros.get)
    with pytest.raises(ErroConfiguracao, match=f"{campo} tem de ser um número, {motivo}"):
        regras.carregar_regras()


@pytest.mark.parametrize(
    ("seccao", "campo", "valor", "motivo"),
    [
        ("minimax", "profundidade", 0, "profundidade tem de ser um inteiro, 1 ou mais"),
        ("minimax", "cortes_alfa_beta", 1, "true ou false"),
        ("minimax", "max_nos_minimax", 3, "todas as candidatas"),
        ("minimax", "prazo_ms", 1.5, "prazo_ms tem de ser um inteiro"),
        ("minimax", "peso_rio", -1, "peso_rio tem de ser um número"),
        ("sitios", "perto", "muito", "perto tem de ser um número"),
        ("sitios", "servir", None, "servir tem de ser um número"),
        ("qlearning", "gama", 1.5, "gama tem de ser um número, 0 a 1"),
        ("qlearning", "castigo", -1, "castigo tem de ser um número, 0 ou mais"),
        ("qlearning", "ronda", 0, "ronda tem de ser um inteiro"),
        ("qlearning", "epsilon", [0.1, 0.5], "a descer"),
        ("qlearning", "dinheiro", [200, 100], "dinheiro tem de ser"),
        ("qlearning", "poluicao", [1], "poluicao tem de ser"),
    ],
)
def test_engano_no_rival_da_erro_claro(monkeypatch, seccao, campo, valor, motivo):
    ia = carregar("ia")
    ia[seccao][campo] = valor
    ficheiros = {"jogo": carregar("jogo"), "ia": ia}
    monkeypatch.setattr(regras, "carregar", ficheiros.get)
    with pytest.raises(ErroConfiguracao, match=motivo):
        regras.carregar_regras()


@pytest.mark.parametrize(
    ("caminho", "valor", "motivo"),
    [
        (("desafio", "inicio"), 2, "inicio tem de ser um número"),
        (("desafio", "curva"), [], "curva tem de ser uma lista"),
        (("forcas",), {}, "pelo menos uma força"),
        (("forcas", "calmo", "sobe"), 0.1, "força calmo: os campos são"),
        (("forcas", "normal", "folga"), -1, "força normal: folga"),
        (("forcas", "forte", "profundidade"), 0, "força forte: profundidade"),
        (("forcas", "forte", "desce"), 0.70, "sobe tem de ser maior que desce"),
        (("forcas", "forte", "sobe"), 0.30, "sobe tem de ser maior que desce"),
        (("missoes", "turnos"), 0, "turnos tem de ser um inteiro"),
        (("missoes", "subida"), [30, 10], "subida tem de ser"),
        (("missoes", "teto"), 120, "teto tem de ser um número"),
    ],
)
def test_engano_na_adaptacao_da_erro_claro(monkeypatch, caminho, valor, motivo):
    ia = carregar("ia")
    *pais, campo = caminho
    seccao = ia
    for nome in pais:
        seccao = seccao[nome]
    seccao[campo] = valor
    ficheiros = {"jogo": carregar("jogo"), "ia": ia}
    monkeypatch.setattr(regras, "carregar", ficheiros.get)
    with pytest.raises(ErroConfiguracao, match=motivo):
        regras.carregar_regras()


@pytest.mark.parametrize(
    ("mudar", "motivo"),
    [
        (lambda m: m.update(escla=m["escola"]), "não existe esse edifício"),
        (lambda m: m["escola"].update(custo=0), "custo tem de ser"),
        (lambda m: m["escola"]["muda"].update(alcanse=3), "não existe o campo 'alcanse'"),
    ],
)
def test_uma_melhoria_mal_escrita_nao_passa(mudar, motivo):
    dados = deepcopy(regras.carregar_regras().dados)
    mudar(dados["melhorias"])
    with pytest.raises(ErroConfiguracao, match=motivo):
        regras._validar_melhorias(regras.Regras(dados))
