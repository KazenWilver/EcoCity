<!-- Feito por `python -m scripts.experiencias`. Não editar à mão. -->

# Resultados das experiências

Cada ± e cada intervalo é uma margem de erro a 95 %. O significado está em
`DECISOES.md`, secção 16. As medições, uma a uma, estão em `dados/`.

## E1. Que algoritmo de caminho é melhor?

1000 estradas em 100 cidades a meio de partidas ao acaso. Semente 1. A margem conta uma média por cidade.

**Os cinco algoritmos**

| Algoritmo | Nós | Custo a mais | Óptimas | Rua nova (casas) | Mediana ms (percentil 90) |
|---|--:|--:|--:|--:|--:|
| BFS | 49,7 ± 1,3 | 40,3 % (36,8 a 43,8) | 29,4 ± 3,3 % | 4,9 ± 0,2 | 0,216 (0,354) |
| DFS | 38,2 ± 1,8 | 489,7 % (465,8 a 516,4) | 11,1 ± 2,0 % | 22,2 ± 1,2 | 0,187 (0,288) |
| UCS | 31,1 ± 1,0 | 0,0 % (0,0 a 0,0) | 100,0 ± 0,0 % | 2,3 ± 0,2 | 0,139 (0,249) |
| Gulosa | 8,5 ± 0,2 | 42,5 % (38,9 a 46,2) | 28,8 ± 3,2 % | 5,0 ± 0,2 | 0,037 (0,060) |
| A\* | 15,5 ± 0,9 | 0,0 % (0,0 a 0,0) | 100,0 ± 0,0 % | 2,3 ± 0,2 | 0,060 (0,144) |

![Nós e custo de cada algoritmo de caminho](../figuras/e1_caminhos.png)

## E2. Que efeito tem o peso `w` da heurística no A\*?

1000 estradas em 100 cidades a meio de partidas ao acaso. Semente 1. A margem conta uma média por cidade.

**A\* com seis pesos**

| Peso | Nós | Custo a mais | Óptimas | Rua nova (casas) | Mediana ms (percentil 90) |
|---|--:|--:|--:|--:|--:|
| w = 0,0 | 31,1 ± 1,0 | 0,0 % (0,0 a 0,0) | 100,0 ± 0,0 % | 2,3 ± 0,2 | 0,118 (0,255) |
| w = 0,5 | 21,7 ± 0,9 | 0,0 % (0,0 a 0,0) | 100,0 ± 0,0 % | 2,3 ± 0,2 | 0,075 (0,194) |
| w = 1,0 | 15,5 ± 0,9 | 0,0 % (0,0 a 0,0) | 100,0 ± 0,0 % | 2,3 ± 0,2 | 0,050 (0,143) |
| w = 1,5 | 13,6 ± 0,8 | 0,1 % (0,0 a 0,2) | 99,2 ± 0,6 % | 2,4 ± 0,2 | 0,043 (0,128) |
| w = 2,0 | 12,4 ± 0,6 | 0,9 % (0,6 a 1,1) | 95,1 ± 1,5 % | 2,5 ± 0,2 | 0,042 (0,113) |
| w = 5,0 | 8,5 ± 0,2 | 21,0 % (18,3 a 23,7) | 58,3 ± 4,2 % | 3,8 ± 0,3 | 0,033 (0,065) |

Com w = 0, o A\* é o UCS. Com w até 1, a heurística nunca exagera e o custo é o menor.

![Nós e custo do A* conforme o peso da heurística](../figuras/e2_peso.png)

## E3. Quanto poupam os cortes alfa-beta?

200 cidades a meio de uma partida, sementes 0 a 199. Cada uma é analisada com e sem cortes. Os nós são estados visitados numa jogada do rival, sem o limite de estados do jogo. Os tempos foram medidos com vários processos ao mesmo tempo: servem para comparar entre si.

**Com e sem cortes**

| Jogadas à frente | Nós sem cortes | Nós com cortes | Poupa, por cidade | Do pior ao melhor caso | ms sem (percentil 90) | ms com (percentil 90) | Mesmo valor |
|---|--:|--:|--:|--:|--:|--:|--:|
| 1 | 8 ± 0 | 8 ± 0 | 0 ± 0 % | 0 a 0 % | 26 (76) | 26 (65) | 200 de 200 |
| 2 | 78 ± 1 | 35 ± 1 | 55 ± 2 % | 0 a 61 % | 367 (767) | 204 (513) | 200 de 200 |
| 3 | 647 ± 12 | 186 ± 10 | 71 ± 2 % | 0 a 81 % | 3 103 (5 743) | 892 (2 285) | 200 de 200 |

![Estados visitados pelo Minimax com e sem cortes alfa-beta](../figuras/e3_cortes.png)

## E4. Que técnica de CSP mais ajuda?

200 planos de 4 edifícios sorteados, em cidades a meio de partidas ao acaso. Semente 1. O OR-Tools é o árbitro: 110 têm solução e 90 não. Desiste-se ao fim de 20 000 nós, e isso conta como errado.

**Planos com solução**

| Técnica | Nós, média | Nós, mediana | Retrocessos | Mediana ms (percentil 90) | Respostas certas |
|---|--:|--:|--:|--:|--:|
| simples | 8,6 ± 0,4 | 9 | 0,0 ± 0,0 | 0,07 (0,11) | 110 de 110 (97 a 100 %) |
| + MRV | 8,5 ± 0,4 | 10 | 0,0 ± 0,0 | 0,04 (0,06) | 110 de 110 (97 a 100 %) |
| + FC | 4,0 ± 0,0 | 4 | 0,0 ± 0,0 | 0,77 (1,25) | 110 de 110 (97 a 100 %) |
| + AC-3 | 4,0 ± 0,0 | 4 | 0,0 ± 0,0 | 2,38 (4,19) | 110 de 110 (97 a 100 %) |
| MRV + FC | 4,0 ± 0,0 | 4 | 0,0 ± 0,0 | 0,88 (1,28) | 110 de 110 (97 a 100 %) |
| todas | 4,0 ± 0,0 | 4 | 0,0 ± 0,0 | 3,47 (5,21) | 110 de 110 (97 a 100 %) |
| conflitos mínimos | 2,7 ± 3,6 | 0 | – | 0,03 (0,84) | 109 de 110 (95 a 100 %) |
| OR-Tools | – | – | – | 43,94 (92,01) | 110 de 110 (97 a 100 %) |

**Planos sem solução**

| Técnica | Nós, média | Nós, mediana | Retrocessos | Mediana ms (percentil 90) | Respostas certas |
|---|--:|--:|--:|--:|--:|
| simples | 2 708,0 ± 1 287,2 | 94 | 2 218,4 ± 1 075,3 | 0,27 (37,76) | 81 de 90 (82 a 95 %) |
| + MRV | 15,9 ± 6,7 | 0 | 0,0 ± 0,0 | 0,01 (0,23) | 90 de 90 (96 a 100 %) |
| + FC | 67,7 ± 9,2 | 91 | 0,0 ± 0,0 | 0,23 (5,14) | 90 de 90 (96 a 100 %) |
| + AC-3 | 23,3 ± 8,6 | 0 | 0,0 ± 0,0 | 0,13 (1,50) | 90 de 90 (96 a 100 %) |
| MRV + FC | 15,9 ± 6,7 | 0 | 0,0 ± 0,0 | 0,01 (0,19) | 90 de 90 (96 a 100 %) |
| todas | 15,9 ± 6,7 | 0 | 0,0 ± 0,0 | 0,10 (1,37) | 90 de 90 (96 a 100 %) |
| conflitos mínimos | 53,3 ± 18,4 | 0 | – | 0,00 (74,70) | 0 de 90 (0 a 4 %) |
| OR-Tools | – | – | – | 30,20 (56,55) | 90 de 90 (96 a 100 %) |

Nos conflitos mínimos contam-se valores mudados, até 200. O tempo do OR-Tools inclui construir o modelo.

![Nós experimentados por cada ajuda do CSP](../figuras/e4_csp.png)

## E5. Que modelo classifica melhor o estilo do jogador?

Treino com semente 16. Teste com 480 partidas de uma família de jogadores que o treino nunca viu e 456 de famílias conhecidas. O intervalo do F1 macro vem de 1000 sorteios das partidas de teste. Não conta a sorte do treino, que se fez uma vez. A regra de escolha usa só a validação: ganhou Regressão logística.

**F1 macro, família nova**

| Modelo | Turno 5 | Turno 10 | Turno 15 |
|---|--:|--:|--:|
| Regressão logística | 0,79 (0,75 a 0,83) | 0,77 (0,73 a 0,81) | 0,80 (0,76 a 0,83) |
| Árvore de decisão | 0,79 (0,75 a 0,82) | 0,77 (0,73 a 0,81) | 0,75 (0,72 a 0,79) |
| MLP | 0,78 (0,75 a 0,82) | 0,76 (0,72 a 0,79) | 0,78 (0,75 a 0,82) |
| Referência | 0,10 (0,09 a 0,11) | 0,10 (0,09 a 0,11) | 0,10 (0,09 a 0,11) |

**F1 macro, famílias conhecidas**

| Modelo | Turno 5 | Turno 10 | Turno 15 |
|---|--:|--:|--:|
| Regressão logística | 0,68 (0,63 a 0,72) | 0,76 (0,72 a 0,79) | 0,78 (0,75 a 0,82) |
| Árvore de decisão | 0,64 (0,60 a 0,68) | 0,74 (0,70 a 0,78) | 0,76 (0,73 a 0,80) |
| MLP | 0,69 (0,65 a 0,73) | 0,76 (0,73 a 0,80) | 0,79 (0,76 a 0,83) |
| Referência | 0,10 (0,09 a 0,11) | 0,10 (0,09 a 0,11) | 0,10 (0,09 a 0,11) |

**Regressão logística contra os outros, turno 10, família nova**

| Contra | Diferença de F1 | Intervalo | Há diferença? |
|---|--:|--:|--:|
| Árvore de decisão | +0,002 | −0,032 a +0,037 | não |
| MLP | +0,015 | −0,010 a +0,041 | não |
| Referência | +0,672 | +0,631 a +0,713 | sim |

![F1 dos modelos por turno e matriz de confusão](../figuras/e5_classificador.png)

## E6. Que agente joga melhor?

2000 partidas: 100 começos por par, sementes 0 a 99, cada um jogado dos dois lados. O treino do Q-learning não viu nenhum. Vencer é ter o IDS mais alto no fim. O intervalo das vitórias é o de Wilson.

**Par a par**

| Par | Vence | Intervalo de Wilson | Margem por começo | Vitórias / empates / derrotas | IDS médio | Diferença de IDS |
|---|--:|--:|--:|--:|--:|--:|
| Minimax contra Utilidade | 64,0 % | 57,1 a 70,3 | ± 8,2 | 128 / 5 / 67 | 93,5 contra 92,7 | 0,8 ± 0,4 |
| Minimax contra Q-learning | 89,0 % | 83,9 a 92,6 | ± 4,9 | 178 / 1 / 21 | 93,8 contra 91,3 | 2,5 ± 0,9 |
| Minimax contra Reactivo | 93,0 % | 88,6 a 95,8 | ± 5,0 | 186 / 1 / 13 | 93,5 contra 89,6 | 3,9 ± 0,8 |
| Minimax contra Aleatório | 100,0 % | 98,1 a 100,0 | ± 0,0 | 200 / 0 / 0 | 91,9 contra 21,1 | 70,9 ± 4,4 |
| Utilidade contra Q-learning | 64,5 % | 57,7 a 70,8 | ± 9,2 | 129 / 1 / 70 | 92,4 contra 91,1 | 1,3 ± 1,0 |
| Utilidade contra Reactivo | 89,5 % | 84,5 a 93,0 | ± 5,8 | 179 / 0 / 21 | 92,6 contra 89,7 | 3,0 ± 0,7 |
| Utilidade contra Aleatório | 100,0 % | 98,1 a 100,0 | ± 0,0 | 200 / 0 / 0 | 91,0 contra 21,3 | 69,7 ± 4,5 |
| Q-learning contra Reactivo | 73,5 % | 67,0 a 79,1 | ± 8,3 | 147 / 1 / 52 | 91,0 contra 89,8 | 1,2 ± 0,9 |
| Q-learning contra Aleatório | 99,0 % | 96,4 a 99,7 | ± 2,0 | 198 / 2 / 0 | 87,7 contra 19,4 | 68,3 ± 4,6 |
| Reactivo contra Aleatório | 100,0 % | 98,1 a 100,0 | ± 0,0 | 200 / 0 / 0 | 87,7 contra 20,4 | 67,3 ± 4,4 |

O intervalo de Wilson trata as duas partidas do mesmo começo como independentes. A margem por começo não, e por isso costuma ser maior.

**Classificação**

| Agente | Vence, no total | IDS médio | ms por jogada (percentil 90) |
|---|--:|--:|--:|
| Minimax | 86,5 % | 93,2 ± 0,8 | 763,6 (1 116,5) |
| Utilidade | 71,9 % | 92,2 ± 0,8 | 48,3 (55,1) |
| Q-learning | 54,5 % | 90,3 ± 0,9 | 3,7 (4,5) |
| Reactivo | 35,8 % | 89,2 ± 0,6 | 3,5 (4,6) |
| Aleatório | 0,0 % | 20,5 ± 4,4 | não medido |

O tempo é a mediana de cada partida, com vários processos ao mesmo tempo.

![Vitórias e margem de IDS em cada par de agentes](../figuras/e6_torneio.png)

![Curva de aprendizagem do Q-learning](../figuras/e6_torneio_curva_q.png)

## E7. A adaptação ao jogador funciona?

600 partidas contra o Minimax, com o mapa vazio no começo: 100 por linha, sementes 0 a 99. O mesmo jogador simulado joga com e sem adaptação. O Fraco faz 70 % das jogadas ao acaso, o Médio 20 %, e o Forte procura o maior IDS. A margem é o IDS do jogador menos o do rival.

**O resultado com e sem adaptação**

| Jogador | Margem sem | Margem com | Diferença, partida a partida | Vence sem | Vence com |
|---|--:|--:|--:|--:|--:|
| Fraco | −47,4 ± 5,0 | −41,1 ± 5,2 | +6,3 ± 2,4 | 0 de 100 | 0 de 100 (0 a 4 %) |
| Médio | −29,1 ± 3,6 | −26,3 ± 3,3 | +2,8 ± 1,7 | 1 de 100 | 1 de 100 (0 a 5 %) |
| Forte | −13,2 ± 1,3 | −14,2 ± 1,7 | −1,0 ± 1,2 | 0 de 100 | 2 de 100 (1 a 7 %) |

**O que a adaptação decidiu**

| Jogador | Desafio D no fim | Acaba com o rival Calmo / Normal / Forte | Alvo médio das missões | Cumpridas |
|---|--:|--:|--:|--:|
| Fraco | 0,19 ± 0,06 | 73 / 13 / 14 | 40 | 95 de 304 (31 %) |
| Médio | 0,56 ± 0,08 | 30 / 24 / 46 | 64 | 124 de 334 (37 %) |
| Forte | 0,98 ± 0,02 | 1 / 1 / 98 | 85 | 109 de 312 (35 %) |

![Margem com e sem adaptação, e desafio no fim](../figuras/e7_adaptacao.png)
