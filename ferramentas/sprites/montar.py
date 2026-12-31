"""Junta as poses numa folha por figura, corta as margens vazias e escreve o indice."""

import json
import sys
from pathlib import Path

from PIL import Image

S, D = Path(sys.argv[1]), Path(sys.argv[2])
# Junta ao que ja havia: assim pode refazer-se so um grupo.
ind = (
    json.loads((D / "indice.json").read_text(encoding="utf-8"))
    if (D / "indice.json").exists()
    else {}
)
BASE = {
    "edificios": 52,
    "luzes": 52,
    "ruas": 52,
    "natureza": 52,
    "ferramentas": 56,
    "gente": 16,
    "carros": 32,
    "barcos": 52,
}
for f in sorted(S.rglob("*.png")):
    r = f.relative_to(S)
    if r.parts[0] == "_folhas":
        continue
    im = Image.open(f)
    g = r.parts[0]
    base = 66 if f.stem == "ponte" else BASE[g]
    if g == "luzes":
        im = im.convert("RGB")  # soma-se por cima: o preto nao conta
    c = im.getbbox()
    if c is None:
        continue  # sem vidros
    a = im.crop(c)
    o = D / r
    o.parent.mkdir(parents=True, exist_ok=True)
    a.save(o, optimize=True)
    ind[f"{g}/{f.stem}"] = [
        im.width / 2 - c[0],
        im.height - base - c[1],
    ]  # centro do losango dentro da imagem
for p in sorted((S / "_folhas").glob("*/*")):
    g = p.parent.name
    qs = sorted(p.glob("*.png"))
    ims = {tuple(map(int, q.stem.split("_"))): Image.open(q) for q in qs}
    cs = [i.getbbox() for i in ims.values()]
    c = (min(x[0] for x in cs), min(x[1] for x in cs), max(x[2] for x in cs), max(x[3] for x in cs))
    w, h = c[2] - c[0], c[3] - c[1]
    nd, nq = max(k[0] for k in ims) + 1, max(k[1] for k in ims) + 1
    im0 = next(iter(ims.values()))
    s = Image.new("RGBA", (w * nq, h * nd))
    [s.paste(i.crop(c), (q * w, d * h)) for (d, q), i in ims.items()]
    o = D / g / f"{p.name}.png"
    o.parent.mkdir(parents=True, exist_ok=True)
    s.save(o, optimize=True)
    ind[f"{g}/{p.name}"] = [im0.width / 2 - c[0], im0.height - BASE[g] - c[1], w, h]
(D / "indice.json").write_text(
    json.dumps(ind, indent=0, sort_keys=True) + "\n", encoding="utf-8", newline="\n"
)
print(len(ind), "imagens", sum(f.stat().st_size for f in D.rglob("*.png")) // 1024, "KB")
