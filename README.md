# EcoCity

Jogo de estratégia educativo em que duas cidades partilham o mesmo rio. Ganha quem construir a cidade mais equilibrada; se o rio morrer, perdem as duas.

Projecto final da disciplina de Inteligência Artificial, ISPTEC. Tema n.º 16.

## Estado

Parte 7 de 12: rival e modo demonstração. Já se joga uma partida completa com o rato. A estrada de cada edifício é escolhida pelo A\*, cada morador decide para onde vai e se fica na cidade, e o botão "Onde construir?" coloca até 4 edifícios de uma vez, sem violar as regras. A Kianda deduz o que está mal na cidade, aconselha e explica porquê. O rival usa a lógica, o CSP, o Minimax e o A\*, e o Raio-X mostra como chegou a cada jogada. Também se pode ver dois agentes a jogar sozinhos.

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

No início escolhes entre jogar contra um de quatro agentes e ver uma demonstração.

Clica numa habitação ou num cidadão para ver a sua ficha. F1 abre a ajuda, F2 mostra a pesquisa da estrada no mapa, F3 abre o "Onde construir?", F4 pergunta à Kianda, F11 muda para ecrã inteiro e Esc limpa a escolha. As setas ← e → mostram as decisões anteriores da IA. Na demonstração, Espaço faz pausa e → faz uma jogada. Com `--semente 7`, a partida pode repetir-se.

Para ver uma partida na consola, sem janela:

```powershell
.venv\Scripts\python -m scripts.simular --semente 7
```

Para comparar os cinco algoritmos de caminho:

```powershell
.venv\Scripts\python -m scripts.comparar_caminhos
```

Para medir as técnicas de satisfação de restrições:

```powershell
.venv\Scripts\python -m scripts.comparar_csp
```

Para medir as regras da Kianda e pôr os conselhos à prova:

```powershell
.venv\Scripts\python -m scripts.medir_logica
```

Para pôr dois agentes a jogar sem janela, com os lados trocados:

```powershell
.venv\Scripts\python -m scripts.torneio minimax utilidade --sementes 20
```

Para medir os cortes alfa-beta:

```powershell
.venv\Scripts\python -m scripts.medir_minimax --cidades 40
```

Para só jogar, basta instalar `requirements.txt`.

## Pastas

| Pasta | Conteúdo |
|---|---|
| `ecocity/` | Código do jogo, um subpacote por módulo |
| `config/` | Regras do jogo (`jogo.toml`), parâmetros da IA (`ia.toml`), regras da Kianda (`conhecimento.toml`) e janela (`interface.toml`) |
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
