# EcoCity

Jogo de estratégia educativo em que duas cidades partilham o mesmo rio. Ganha quem construir a cidade mais equilibrada; se o rio morrer, perdem as duas.

Projecto final da disciplina de Inteligência Artificial, ISPTEC. Tema n.º 16.

## Estado

Parte 1 de 12: núcleo da simulação. Já corre uma partida completa entre dois agentes aleatórios, ainda sem janela.

## Instalar e testar

Requer Windows e Python 3.12.

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python -m pytest
```

Para ver uma partida na consola:

```powershell
.venv\Scripts\python -m scripts.simular --semente 7
```

Para só jogar, basta instalar `requirements.txt`.

## Pastas

| Pasta | Conteúdo |
|---|---|
| `ecocity/` | Código do jogo, um subpacote por módulo |
| `config/` | Regras do jogo (`jogo.toml`) e parâmetros da IA (`ia.toml`) |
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
