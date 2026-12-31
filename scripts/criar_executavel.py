"""Cria ``dist/EcoCity``: o jogo para Windows, sem precisar de instalar Python.

Uso: ``python -m scripts.criar_executavel``. No fim, joga três partidas com o ``.exe``.
"""

import shutil
import subprocess
import sys
from pathlib import Path

import PyInstaller.__main__

RAIZ = Path(__file__).resolve().parents[1]
DESTINO = RAIZ / "dist" / "EcoCity"
DENTRO = "ecocity/interface"  # os sons e as imagens vão dentro da pasta do programa
PASTAS = ("letras", "sons", "sprites")

# O jogo não as usa. O Pygame traz o NumPy atrás, se o encontrar.
FORA = ("numpy", "sklearn", "scipy", "pandas", "gymnasium", "matplotlib", "networkx", "ortools")
FORA_TAMBEM = ("PIL", "tkinter", "pytest", "setuptools", "ecocity.aprendizagem.treino")

# Ficam ao lado do .exe, para se poderem ler e mudar.
A_VISTA = ("config", "modelos", "CREDITOS.md")

LEIA_ME = """EcoCity

Abre o EcoCity.exe. Não é preciso instalar nada.

O Windows pode avisar que não conhece o programa, porque não está assinado.
Escolhe "Mais informações" e depois "Executar mesmo assim".

A pasta config tem os parâmetros do jogo. Podes mudá-los com o Bloco de Notas.
O teu progresso fica na pasta perfis. Apaga-a para começar do zero.
Deixa a pasta num sítio onde possas escrever, como os Documentos.
"""


def criar() -> None:
    excluir = [f"--exclude-module={nome}" for nome in (*FORA, *FORA_TAMBEM)]
    PyInstaller.__main__.run(
        [
            str(RAIZ / "ecocity" / "__main__.py"),
            "--name=EcoCity",
            "--windowed",
            "--noconfirm",
            "--log-level=WARN",
            f"--paths={RAIZ}",
            *(
                f"--add-data={RAIZ / DENTRO / nome};{DENTRO}/{nome}"
                for nome in ("letras", "sons", "sprites")
            ),
            f"--distpath={RAIZ / 'dist'}",
            f"--workpath={RAIZ / 'build'}",
            f"--specpath={RAIZ / 'build'}",
            *excluir,
        ]
    )
    for nome in A_VISTA:
        origem = RAIZ / nome
        if origem.is_dir():
            shutil.copytree(origem, DESTINO / nome)
        else:
            shutil.copy2(origem, DESTINO / nome)
    (DESTINO / "LEIA-ME.txt").write_text(LEIA_ME, encoding="utf-8")


def ensaiar() -> int:
    codigo = subprocess.run([DESTINO / "EcoCity.exe", "--ensaio"], timeout=300).returncode
    relato = DESTINO / "ensaio.txt"
    print(relato.read_text(encoding="utf-8"))
    relato.unlink()
    return codigo


if __name__ == "__main__":
    criar()
    peso = sum(f.stat().st_size for f in DESTINO.rglob("*") if f.is_file()) / 1e6
    print(f"{DESTINO}: {peso:.0f} MB")
    sys.exit(ensaiar())
