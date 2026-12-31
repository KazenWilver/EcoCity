# Receita das imagens

Transforma os modelos 3D de Kenney (CC0) nas imagens de `ecocity/interface/sprites/`. O jogo não precisa disto: serve só para refazer ou acrescentar imagens.

| Ficheiro | O que faz |
|---|---|
| `paletas.py` | Muda as cores dos modelos |
| `pecas.mjs` | Diz que peças formam cada edifício, pessoa, rua ou planta |
| `estudio.*` | A câmara e a luz, com three.js, num Chromium sem janela |
| `gerar.mjs` | Fotografa tudo |
| `montar.py` | Corta as margens, junta as passadas em folhas e escreve `indice.json` |

## Refazer

Precisa de Node, `three`, `playwright-core`, um Chromium e Pillow. Os ficheiros esperam esta disposição:

```text
trabalho/
  mod/<pacote>/    cada pacote de CREDITOS.md, extraído
  render/          uma cópia desta pasta, com uma pasta tex/ vazia
```

Dentro de `render/`:

```powershell
python paletas.py
node gerar.mjs saida
python montar.py saida <projecto>/ecocity/interface/sprites
```

Cada losango tem 192 pontos de largura. O índice diz, para cada imagem, que ponto dela assenta no meio da casa.
