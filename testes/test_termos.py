import random

import pytest

from ecocity.logica.termos import (
    Atomo,
    ErroLogica,
    Variavel,
    facto,
    ler_atomo,
    substituir,
    unificar,
)

X, Y = Variavel("x"), Variavel("y")


def test_uma_letra_minuscula_e_uma_variavel():
    assert ler_atomo("Falta( clinica , h )") == Atomo("Falta", ("clinica", Variavel("h")))
    assert ler_atomo("Humano(Sócrates)") == facto("Humano", "Sócrates")
    assert str(ler_atomo("Vende(x,z,y)")) == "Vende(x, z, y)"


@pytest.mark.parametrize(
    "texto", ["falta(x)", "Falta", "Falta()", "Falta(x,)", "A(B(x))", "A(x y)"]
)
def test_atomo_mal_escrito_da_erro(texto):
    with pytest.raises(ErroLogica, match="não tem a forma|argumento"):
        ler_atomo(texto)


@pytest.mark.parametrize(
    ("a", "b", "esperado"),
    [
        ("Ensina(x, IA)", "Ensina(João, IA)", {X: "João"}),  # o exemplo dos slides
        ("Ensina(João, IA)", "Ensina(x, IA)", {X: "João"}),
        ("Gosta(x, Rui)", "Gosta(Ana, y)", {X: "Ana", Y: "Rui"}),
        ("Gosta(x, x)", "Gosta(y, Rui)", {X: Y, Y: "Rui"}),
        ("Gosta(x, y)", "Gosta(y, x)", {X: Y}),
        ("Gosta(x, x)", "Gosta(Ana, Rui)", None),
        ("Defice(energia, d)", "Defice(agua, d1)", None),
        ("Defice(energia)", "Defice(energia, d1)", None),
        ("Humano(x)", "Mortal(x)", None),
    ],
)
def test_unificar(a, b, esperado):
    assert unificar(ler_atomo(a), ler_atomo(b)) == esperado


def test_unificar_respeita_as_trocas_feitas_e_nao_as_altera():
    antes = {X: "Ana"}
    assert unificar(ler_atomo("Gosta(x, y)"), ler_atomo("Gosta(Rui, Eva)"), antes) is None
    assert unificar(ler_atomo("Gosta(x, y)"), ler_atomo("Gosta(Ana, Eva)"), antes) == {
        X: "Ana",
        Y: "Eva",
    }
    assert antes == {X: "Ana"}


def test_as_trocas_tornam_mesmo_os_dois_iguais():
    """Pares ao acaso. Se não unificam, nenhuma troca possível os torna iguais."""
    acaso = random.Random(1)
    z, nomes = Variavel("z"), ("a1", "b1")
    todas = [{X: i, Y: j, z: k} for i in nomes for j in nomes for k in nomes]
    unificados = 0
    for _ in range(3000):
        a, b = (Atomo("P", tuple(acaso.choices((X, Y, z, *nomes), k=3))) for _ in range(2))
        trocas = unificar(a, b)
        if trocas is None:
            assert all(substituir(a, t) != substituir(b, t) for t in todas)
        else:
            assert substituir(a, trocas) == substituir(b, trocas)
            unificados += 1
    assert 500 < unificados < 2900
