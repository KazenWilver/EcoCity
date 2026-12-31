# Créditos

Todos os recursos do EcoCity que não são código escrito para o projecto.

## Imagens

Não há ficheiros de imagem. Os edifícios, os ícones, as pessoas e o mapa são desenhados por código, em `ecocity/interface/icones.py` e `mapa.py`.

## Sons

Os oito sons de `ecocity/interface/sons/` são nossos. O programa `scripts/criar_sons.py` cria-os com ondas e ruído, sem gravações de ninguém.

## Letras

| Letra | De quem é | Como a usamos |
|---|---|---|
| Trebuchet MS e as alternativas da lista em `tema.py` | Microsoft e outros | A que já está instalada no computador; não vai na pasta do jogo |
| FreeSansBold | Vem com o Pygame | Só se o computador não tiver nenhuma das outras |

## Programas que vão com o jogo

| Programa | Versão | Licença | Para quê |
|---|---|---|---|
| Python | 3.12 | PSF License | A linguagem |
| Pygame | 2.6.1 | LGPL 2.1 | Janela, desenho, teclado e som |
| SDL 2 e as bibliotecas que o Pygame traz | 2.28.4 | zlib e outras livres | Base do Pygame |
| PyInstaller | 6.22.3 | GPL 2 com excepção para o programa criado | Arranque do executável |

## Programas só de desenvolvimento

Não vão com o jogo.

| Programa | Licença | Para quê |
|---|---|---|
| NumPy | BSD 3 e outras livres | Contas do treino |
| scikit-learn | BSD 3 | Treinar o classificador de estilos |
| pandas | BSD 3 | Ler e resumir tabelas |
| Gymnasium | MIT | Ambiente do Q-learning |
| NetworkX | BSD 3 | Conferir o nosso A* |
| OR-Tools | Apache 2.0 | Conferir o nosso CSP |
| Matplotlib | Matplotlib License, do tipo BSD | Gráficos |
| pytest | MIT | Testes |
| Ruff | MIT | Estilo do código |

## Dados

Os dados de treino são simulados por nós, com `scripts/gerar_dados.py`. As cidades, as pessoas e os números do jogo são inventados.
