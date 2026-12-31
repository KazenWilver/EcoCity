"""Paletas proprias: troca celulas das texturas do Kenney e tira o tom lilas aos cinzentos."""

import colorsys
from pathlib import Path

from PIL import Image

A = Path(__file__).parent
M = A.parent / "mod"
F = "Models/GLB format/Textures/colormap.png"


def neutro(im):
    im = im.convert("RGBA")
    px = im.load()
    feito = {}
    for y in range(im.height):
        for x in range(im.width):
            c = px[x, y]
            if c not in feito:
                h, s, v = colorsys.rgb_to_hsv(*[k / 255 for k in c[:3]])
                if 0.55 < h < 0.75 and s < 0.36:
                    r = colorsys.hsv_to_rgb(0.10, s * 0.22, min(1, v * 1.02))
                    feito[c] = tuple(round(k * 255) for k in r) + (c[3],)
                else:
                    feito[c] = c
            px[x, y] = feito[c]
    return im


def liso(im, cel, cor):
    """Pinta a celula com a cor, mantendo o degrade original."""
    c, fila = cel
    b = im.crop((c * 64, fila * 128, c * 64 + 64, fila * 128 + 128))
    L = b.convert("L")
    mx = max(L.get_flattened_data()) or 1
    n = Image.new("RGBA", b.size)
    q = [
        (
            round(cor[0] * (0.55 + 0.45 * v / mx)),
            round(cor[1] * (0.55 + 0.45 * v / mx)),
            round(cor[2] * (0.55 + 0.45 * v / mx)),
            255,
        )
        for v in L.get_flattened_data()
    ]
    n.putdata(q)
    im.paste(n, (c * 64, fila * 128))


def faz(nome, kit, trocas):
    im = neutro(Image.open(M / kit / F))
    for cel, cor in trocas.items():
        liso(im, cel, cor)
    im.save(A / "tex" / f"{nome}.png")


BARRO, TELHA, VINHO, AZUL = (206, 104, 66), (226, 132, 74), (164, 70, 62), (86, 140, 186)
S = "city-kit-suburban"
T, P = (0, 1), (3, 2)
faz("casa1", S, {T: BARRO, P: (250, 240, 218)})
faz("casa2", S, {T: VINHO, P: (248, 210, 128)})
faz("casa3", S, {T: TELHA, P: (176, 214, 214)})
faz("casa4", S, {T: (120, 92, 78), P: (244, 178, 150)})
faz("escola", S, {T: VINHO, P: (252, 206, 92)})
faz("branco", S, {T: AZUL, P: (252, 252, 248)})
C = "city-kit-commercial"
faz("loja1", C, {T: (214, 70, 62), P: (252, 236, 204)})
faz("loja2", C, {T: (58, 140, 150), P: (246, 196, 120), (1, 2): (236, 226, 204)})
faz("clinica", C, {T: (214, 62, 62), P: (253, 253, 250), (1, 2): (120, 172, 190)})
FABRICA = "city-kit-industrial"
faz("industria", FABRICA, {})
faz("estrada", "city-kit-roads", {})
faz("carro", "car-kit", {})
faz("barco", "watercraft-kit", {})
PELE = {
    (0, 2): (116, 70, 46),
    (1, 2): (104, 62, 42),
    (2, 2): (142, 90, 60),
    (3, 2): (166, 108, 72),
    (1, 3): (62, 46, 42),
    (2, 3): (84, 62, 54),
}
BRANCA = (228, 224, 216)
G = "mini-characters"
faz("pessoa", G, PELE)
faz("idoso", G, PELE | {(0, 2): BRANCA, (3, 3): BRANCA})
faz("conselheiro", G, PELE | {(0, 2): (40, 30, 28)})
faz(
    "estefania",
    G,
    PELE
    | {
        (1, 3): (40, 30, 28),
        (2, 3): (54, 40, 36),
        (6, 2): (246, 200, 80),
        (7, 2): (240, 176, 60),
        (0, 1): (200, 62, 92),
    },
)
faz("reciclagem", FABRICA, {(5, 1): (90, 170, 90)})
im = Image.open(A / "tex/reciclagem.png")
liso(im, (5, 2), (96, 164, 92))
im.save(A / "tex/reciclagem.png")

# Os edifícios melhorados.
COM, IND = "city-kit-commercial", "city-kit-industrial"
faz(
    "predio1",
    COM,
    {T: (214, 120, 80), P: (250, 226, 186), (1, 2): (224, 142, 96), (0, 2): (196, 186, 170)},
)
faz(
    "predio2",
    COM,
    {T: (90, 150, 170), P: (250, 246, 236), (1, 2): (120, 176, 184), (0, 2): (214, 208, 196)},
)
faz("liceu", COM, {T: VINHO, P: (252, 206, 92), (1, 2): (178, 74, 64)})
faz("limpa", IND, {(5, 1): (88, 176, 110), (5, 2): (104, 170, 110), (3, 2): (84, 140, 96)})

# De noite só se vêem os vidros: o resto fica preto, e a imagem soma-se por cima da cidade.
VIDROS = {
    "luz_sub": ((4, 1), (5, 1)),
    "luz_com": ((4, 1), (5, 1)),
    "luz_ind": ((4, 3), (5, 3), (0, 0), (1, 0)),
}
for nome, celulas in VIDROS.items():
    im = Image.new("RGBA", (512, 512), (0, 0, 0, 255))
    for c, fila in celulas:
        im.paste((255, 196, 104, 255), (c * 64, fila * 128, c * 64 + 64, fila * 128 + 128))
    im.save(A / "tex" / f"{nome}.png")
