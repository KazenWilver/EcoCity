# EcoCity

Jogo de estratégia educativo em que duas cidades partilham o mesmo rio. Ganha quem construir a cidade mais equilibrada; se o rio morrer, perdem as duas.

Projecto final da disciplina de Inteligência Artificial, ISPTEC. Tema n.º 16.

## Estado

![Uma partida a meio](docs/figuras/jogo.png)

Versão 1.0. O jogo tem cinco níveis, um guia no primeiro e um modo de equipa, Salvar o Rio, em que tu e a IA cuidam do mesmo rio.

- **Caminhos:** o A\* escolhe a estrada de cada edifício e o destino de cada morador.
- **Restrições:** "Onde construir?" coloca até 4 edifícios de uma vez, sem violar as regras. O mundo do nível 5 é gerado conforme o teu estilo, e prova-se que tem solução.
- **Lógica:** o Willfredy deduz o que está mal na cidade, aconselha e explica porquê.
- **Rival:** usa a lógica, o CSP, o Minimax e o A\*. O Raio-X mostra como chegou a cada jogada.
- **Aprendizagem:** um modelo reconhece o teu estilo, e o desafio e as missões ajustam-se a ti. Outro rival aprendeu a jogar sozinho, com Q-learning.

## Entrega

- **Relatório:** [Relatorio_EcoCity.pdf](docs/relatorio/Relatorio_EcoCity.pdf)
- **Jogar sem instalar nada:** descarrega [EcoCity_Windows.zip](entregavel/EcoCity_Windows.zip), extrai a pasta e abre o `EcoCity.exe`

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

No início escolhes um nível, um jogo livre contra um de cinco agentes, ou uma demonstração. No jogo livre também escolhes a cidade, os turnos (10 a 40), a dificuldade e o tempo. Em **Opções** mudas quem te aconselha, o volume, a velocidade da IA, a letra e o movimento. A partida guarda-se sozinha: usa **Continuar** para voltar a ela.

Arrasta o mapa, ou usa W, A, S e D, para ver outro sítio. A roda do rato aproxima e afasta. C mostra a tua cidade, R a do rival, T as duas, Tab esconde os painéis e M mostra os mapas de calor do ar, da água e dos trajectos.

Escolhe **Melhorar** e clica num edifício teu para o fazer crescer no mesmo sítio. Clica numa habitação ou num cidadão para ver a sua ficha. F1 abre a ajuda, F2 mostra a pesquisa da estrada no mapa, F3 abre o "Onde construir?", F4 pergunta ao Willfredy, F5 mostra o teu estilo, o desafio e a missão, F11 troca entre ecrã inteiro e janela e Esc limpa a escolha ou, se não houver nada aberto, faz pausa. As setas ← e → mostram as decisões anteriores da IA. Na demonstração, Espaço faz pausa e → faz uma jogada. Com `--semente 7`, a partida pode repetir-se.

Para criar a pasta do jogo para Windows, em `dist/EcoCity`, que corre sem Python:

```powershell
.venv\Scripts\python -m scripts.criar_executavel
```

Para fazer as sete experiências do relatório, com todas as tabelas e gráficos:

```powershell
.venv\Scripts\python -m scripts.experiencias
```

Demora cerca de uma hora, quase tudo no torneio e na adaptação. Para repetir só algumas, junta os nomes, por exemplo `e1 e4`. Com `--desenhar` não mede: refaz as tabelas e os gráficos com as medições guardadas. Com `--rapido` mede um décimo dos casos e guarda à parte.

Para medir a dificuldade dos níveis:

```powershell
.venv\Scripts\python -m scripts.medir_niveis --sementes 20
```

Para medir a vantagem de quem joga primeiro e o que os vencedores constroem:

```powershell
.venv\Scripts\python -m scripts.calibrar utilidade
```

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

Para medir as regras do Willfredy e pôr os conselhos à prova:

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

Para gerar os dados e treinar o modelo do estilo:

```powershell
.venv\Scripts\python -m scripts.gerar_dados
```

```powershell
.venv\Scripts\python -m scripts.treinar
```

Para treinar o rival Q-learning e ver a curva (cerca de 2 minutos; com `--partidas 600`, menos de um):

```powershell
.venv\Scripts\python -m scripts.treinar_q
```

Para medir o que ele aprendeu, contra si próprio sem treino:

```powershell
.venv\Scripts\python -m scripts.torneio qlearning sem_treino --sementes 100
```

Para medir a adaptação ao jogador:

```powershell
.venv\Scripts\python -m scripts.medir_adaptacao previsao
```

"Ajudar o estudo", na janela inicial, grava uma partida jogada com uma carta secreta, só depois de a pessoa aceitar. Para testar o modelo com essas partidas:

```powershell
.venv\Scripts\python -m scripts.avaliar_pessoas
```

Para só jogar, basta instalar `requirements.txt`.

## Pastas

| Pasta | Conteúdo |
|---|---|
| `ecocity/` | Código do jogo, um subpacote por módulo |
| `config/` | Regras do jogo (`jogo.toml`), níveis (`niveis.toml`), parâmetros da IA (`ia.toml`), regras do Willfredy (`conhecimento.toml`) e janela (`interface.toml`) |
| `testes/` | Testes automáticos |
| `scripts/` | Treino, torneios e experiências |
| `dados/`, `modelos/` | Partidas simuladas, o modelo do estilo e a tabela do Q-learning |
| `ferramentas/` | A receita das imagens do jogo; não é precisa para jogar |
| `entregavel/` | O relatório e o jogo pronto para Windows |
| `docs/` | Relatório, plano, decisões, resultados das experiências e figuras |

## Inteligência Artificial

| Domínio | Uso no jogo |
|---|---|
| Agentes | Cidadãos com necessidades diferentes e presidente rival |
| Pesquisa | BFS, DFS, UCS, Gulosa e A\* nos caminhos; Minimax nas decisões do rival |
| CSP | Localização dos edifícios e mundo do nível 5 |
| Lógica | Conselheiro que deduz problemas e explica porquê |
| Aprendizagem | Classificação do estilo do jogador e rival com Q-learning |

## Documentação

- [Relatório](docs/relatorio/Relatorio_EcoCity.pdf): o projecto completo, com resultados e limitações
- [Plano do projecto](docs/PLANO.md): regras, IA, arquitectura, partes e critérios de validação
- [Decisões explicadas](docs/DECISOES.md): o porquê de cada escolha, com exemplos
- [Resultados das experiências](docs/resultados/RESULTADOS.md): tabelas e gráficos, com margens de erro
- [Teste com pessoas](docs/TESTE_COM_PESSOAS.md): guião e folha de registo
- [Créditos](CREDITOS.md): o que não foi feito por nós
