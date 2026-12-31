# EcoCity

Jogo de estratégia educativo em que duas cidades partilham o mesmo rio. Ganha quem construir a cidade mais equilibrada; se o rio morrer, perdem as duas.

Projecto final da disciplina de Inteligência Artificial, ISPTEC. Tema n.º 16.

## Estado

Parte 4 de 12: cidadãos autónomos. Já se joga uma partida completa com o rato. A estrada de cada edifício é escolhida pelo A\*, e cada morador decide para onde vai e se fica na cidade. O rival ainda joga ao acaso.

## Instalar e testar

Requer Windows e Python 3.12.

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python -m pytest
```

Para jogar:

```powershell
.venv\Scripts\python -m ecocity
```

Clica numa habitação ou num cidadão para ver a sua ficha. F1 abre a ajuda, F2 mostra a pesquisa da estrada no mapa, F11 muda para ecrã inteiro e Esc limpa a escolha. Com `--semente 7`, o sorteio do rival pode repetir-se.

Para ver uma partida na consola, sem janela:

```powershell
.venv\Scripts\python -m scripts.simular --semente 7
```

Para comparar os cinco algoritmos de caminho:

```powershell
.venv\Scripts\python -m scripts.comparar_caminhos
```

Para só jogar, basta instalar `requirements.txt`.

## Pastas

| Pasta | Conteúdo |
|---|---|
| `ecocity/` | Código do jogo, um subpacote por módulo |
| `config/` | Regras do jogo (`jogo.toml`), parâmetros da IA (`ia.toml`) e janela (`interface.toml`) |
| `testes/` | Testes automáticos |
| `scripts/` | Treino, torneios e experiências |
| `docs/` | Plano e, mais tarde, relatório |

## Inteligência Artificial

| Domínio | Uso no jogo |
|---|---|
| Agentes | Cidadãos com necessidades diferentes e presidente rival |
| Pesquisa | BFS, DFS, UCS, Gulosa e A\* nos caminhos; Minimax nas decisões do rival |
| CSP | Localização dos edifícios |
| Lógica | Conselheira que deduz problemas e explica porquê |
| Aprendizagem | Classificação do estilo do jogador e rival com Q-learning |

## Documentação

- [Plano do projecto](docs/PLANO.md): regras, IA, arquitectura, partes e critérios de validação
- [Decisões explicadas](docs/DECISOES.md): o porquê de cada escolha, com exemplos
