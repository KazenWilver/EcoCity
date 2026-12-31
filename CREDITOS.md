# Créditos

Todos os recursos do EcoCity que não são código escrito para o projecto.

## Imagens

As imagens de `ecocity/interface/sprites/` foram feitas por nós a partir de modelos 3D de **Kenney** (kenney.nl), todos com licença **CC0 1.0**: domínio público, sem obrigação de citar. Descarregados das páginas do autor em OpenGameArt.

| Pacote | Versão | Usado em |
|---|---|---|
| [City Kit (Suburban)](https://opengameart.org/content/city-kit-suburban) | 2.0 | Habitações, escola |
| [City Kit (Commercial)](https://opengameart.org/content/city-kit-commercial) | 2.1 | Comércio, clínica |
| [City Kit (Industrial)](https://opengameart.org/content/city-kit-industrial) | 2.0 | Indústria, central a gasóleo, reciclagem |
| [City Kit (Roads)](https://opengameart.org/content/city-kit-roads) | 2.2 | Ruas |
| [Nature Kit](https://opengameart.org/content/nature-kit) | 2.1 | Árvores, plantas, pedras |
| [Mini Characters](https://opengameart.org/content/mini-characters) | 2.0 | Pessoas e o Willfredy |
| [Car Kit](https://opengameart.org/content/car-kit) | 3.1 | Carros |
| [Watercraft Kit](https://opengameart.org/content/watercraft-kit) | – | Barcos |

As cores, a composição de cada lote e as poses são nossas. A receita está em `ferramentas/sprites/`. O chão, o rio, o fumo e os painéis são desenhados por código.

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
| three.js e Playwright | MIT e Apache 2.0 | Fotografar os modelos 3D |
| Pillow | MIT-CMU | Recortar e juntar as imagens |

## Dados

Os dados de treino são simulados por nós, com `scripts/gerar_dados.py`. As cidades, as pessoas e os números do jogo são inventados.
