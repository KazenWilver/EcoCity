import random
from itertools import product

import pytest

from ecocity.logica.motor import Inferencia, encadear, ler_regra
from ecocity.logica.termos import Atomo, ErroLogica, facto, ler_atomo, substituir


def deduzir(factos: list[str], *regras: str) -> Inferencia:
    lidas = [ler_regra(f"R{i}", texto) for i, texto in enumerate(regras, start=1)]
    return encadear([ler_atomo(f) for f in factos], lidas)


def test_socrates_e_mortal():
    saber = deduzir(["Humano(Sócrates)"], "Humano(x) => Mortal(x)")
    assert saber.conclusoes == [facto("Mortal", "Sócrates")]
    assert facto("Mortal", "Platão") not in saber


WEST = (
    "Americano(x) e Arma(y) e Nacao(z) e Hostil(z) e Vende(x, z, y) => Criminoso(x)",
    "Missil(x) e Possui(Nono, x) => Vende(West, Nono, x)",
    "Missil(x) => Arma(x)",
    "Inimigo(x, America) => Hostil(x)",
)
# "Nono tem mísseis" é um existencial. Dá-se um nome ao míssil: M1.
FACTOS_WEST = [
    "Americano(West)", "Nacao(Nono)", "Nacao(America)", "Inimigo(Nono, America)",
    "Possui(Nono, M1)", "Missil(M1)",
]  # fmt: skip


def test_o_capitao_west_e_criminoso():
    saber = deduzir(FACTOS_WEST, *WEST)
    culpa = facto("Criminoso", "West")
    assert [f for f in saber.conclusoes if f.predicado == "Criminoso"] == [culpa]
    assert saber.voltas[culpa] == 2
    assert [str(f) for f in saber.prova(culpa).premissas] == [
        "Americano(West)", "Arma(M1)", "Nacao(Nono)", "Hostil(Nono)", "Vende(West, Nono, M1)",
    ]  # fmt: skip


@pytest.mark.parametrize("retirado", [f for f in FACTOS_WEST if f != "Nacao(America)"])
def test_sem_um_dos_factos_necessarios_west_nao_e_criminoso(retirado):
    saber = deduzir([f for f in FACTOS_WEST if f != retirado], *WEST)
    assert facto("Criminoso", "West") not in saber


def test_regras_em_circulo_terminam_e_a_explicacao_tambem():
    saber = deduzir(["A(um)"], "A(x) => B(x)", "B(x) => C(x)", "C(x) => A(x)", "C(x) => C(x)")
    assert saber.conclusoes == [facto("B", "um"), facto("C", "um")]
    assert saber.prova(facto("A", "um")) is None  # foi percebido
    assert saber.prova(facto("C", "um")).premissas == (facto("B", "um"),)


def test_as_regras_podem_usar_a_propria_conclusao():
    """Quem descende de quem: o número de voltas depende dos factos, não das regras."""
    pais = [f"Pai(p{i}, p{i + 1})" for i in range(8)]
    saber = deduzir(
        pais, "Pai(x, y) => Antepassado(x, y)", "Pai(x, y) e Antepassado(y, z) => Antepassado(x, z)"
    )
    assert len(saber.conclusoes) == 8 * 9 // 2
    assert saber.voltas[facto("Antepassado", "p0", "p8")] == 8


def test_guarda_todas_as_razoes_e_a_primeira_e_a_mais_curta():
    saber = deduzir(["A(um)", "B(um)"], "A(x) => C(x)", "C(x) => D(x)", "B(x) => D(x)")
    razoes = saber.provas[facto("D", "um")]
    assert [p.regra.id for p in razoes] == ["R3", "R2"]
    assert saber.regras_usadas == ["R1", "R3", "R2"]


@pytest.mark.parametrize(
    ("texto", "motivo"),
    [
        ("A(x), B(x)", "falta '=>'"),
        ("A(x) => B(x) => C(x)", "mais de um"),
        ("A(x) => B(y)", "y aparece na conclusão"),
        ("A(x) ou B(x) => C(x)", "não tem a forma"),
        ("=> C(um)", "não tem a forma"),
    ],
)
def test_regra_mal_escrita_diz_qual_e_o_erro(texto, motivo):
    with pytest.raises(ErroLogica, match=f"^R7: .*{motivo}"):
        ler_regra("R7", texto)


def test_um_facto_nao_tem_variaveis():
    with pytest.raises(ErroLogica, match="variáveis"):
        deduzir(["A(x)"])


def _forca_bruta(factos: set[Atomo], regras, nomes) -> set[Atomo]:
    """Outro caminho para o mesmo resultado: troca as variáveis por todos os nomes possíveis."""
    concretas = []
    for regra in regras:
        variaveis = sorted({v for p in regra.premissas for v in p.variaveis}, key=str)
        for valores in product(nomes, repeat=len(variaveis)):
            trocas = dict(zip(variaveis, valores, strict=True))
            premissas = {substituir(p, trocas) for p in regra.premissas}
            concretas.append((premissas, substituir(regra.conclusao, trocas)))
    sabe = set(factos)
    while novos := {c for premissas, c in concretas if premissas <= sabe} - sabe:
        sabe |= novos
    return sabe


@pytest.mark.parametrize("semente", range(300))
def test_da_o_mesmo_que_a_forca_bruta(semente):
    """Bases ao acaso, muitas delas com regras em círculo."""
    acaso = random.Random(semente)
    nomes, predicados = ("a1", "b1", "c1"), {"P": 1, "Q": 2, "R": 1, "S": 2}

    def atomo(escolhas) -> str:
        nome = acaso.choice(list(predicados))
        return f"{nome}({', '.join(acaso.choices(escolhas, k=predicados[nome]))})"

    factos = {ler_atomo(atomo(nomes)) for _ in range(acaso.randint(1, 5))}
    regras = []
    while len(regras) < 5:
        premissas = " e ".join(atomo("xyz") for _ in range(acaso.randint(1, 3)))
        try:
            regras.append(ler_regra(f"R{len(regras)}", f"{premissas} => {atomo('xyz')}"))
        except ErroLogica:  # a conclusão tinha uma variável solta
            continue
    saber = encadear(factos, regras)
    assert set(saber.voltas) == _forca_bruta(factos, regras, nomes)

    acaso.shuffle(regras)  # a ordem das regras não muda o que se conclui
    assert encadear(factos, regras).voltas == saber.voltas
    for conclusao in saber.conclusoes:
        prova = saber.prova(conclusao)
        assert all(saber.voltas[p] < saber.voltas[conclusao] for p in prova.premissas)
