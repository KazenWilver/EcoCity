<!-- Feito por `python -m scripts.experiencias`. Não editar à mão. -->

# Resultados das experiências

Cada ± e cada intervalo é uma margem de erro a 95 %. O significado está em
`DECISOES.md`, secção 16. As medições, uma a uma, estão em `dados/`.

## E1. Que algoritmo de caminho é melhor?

1000 estradas em 100 cidades a meio de partidas ao acaso. Semente 1. A margem conta uma média por cidade.

**Os cinco algoritmos**

| Algoritmo | Nós | Custo a mais | Óptimas | Rua nova (casas) | Mediana ms (percentil 90) |
|---|--:|--:|--:|--:|--:|
| BFS | 50,7 ± 1,4 | 39,7 % (36,7 a 42,6) | 28,4 ± 3,2 % | 5,1 ± 0,2 | 0,131 (0,190) |
| DFS | 38,4 ± 1,6 | 495,3 % (468,0 a 521,9) | 11,0 ± 2,1 % | 23,0 ± 1,3 | 0,103 (0,151) |
| UCS | 31,8 ± 1,0 | 0,0 % (0,0 a 0,0) | 100,0 ± 0,0 % | 2,4 ± 0,2 | 0,077 (0,131) |
| Gulosa | 8,6 ± 0,2 | 41,6 % (38,5 a 44,8) | 28,1 ± 3,2 % | 5,1 ± 0,2 | 0,020 (0,031) |
| A\* | 16,2 ± 0,9 | 0,0 % (0,0 a 0,0) | 100,0 ± 0,0 % | 2,4 ± 0,2 | 0,032 (0,082) |

![Nós e custo de cada algoritmo de caminho](../figuras/e1_caminhos.png)

## E2. Que efeito tem o peso `w` da heurística no A\*?

1000 estradas em 100 cidades a meio de partidas ao acaso. Semente 1. A margem conta uma média por cidade.

**A\* com seis pesos**

| Peso | Nós | Custo a mais | Óptimas | Rua nova (casas) | Mediana ms (percentil 90) |
|---|--:|--:|--:|--:|--:|
| w = 0,0 | 31,8 ± 1,0 | 0,0 % (0,0 a 0,0) | 100,0 ± 0,0 % | 2,4 ± 0,2 | 0,080 (0,141) |
| w = 0,5 | 22,3 ± 0,9 | 0,0 % (0,0 a 0,0) | 100,0 ± 0,0 % | 2,4 ± 0,2 | 0,050 (0,111) |
| w = 1,0 | 16,2 ± 0,9 | 0,0 % (0,0 a 0,0) | 100,0 ± 0,0 % | 2,4 ± 0,2 | 0,032 (0,085) |
| w = 1,5 | 14,0 ± 0,7 | 0,1 % (0,0 a 0,1) | 99,6 ± 0,4 % | 2,5 ± 0,2 | 0,027 (0,072) |
| w = 2,0 | 12,7 ± 0,6 | 0,7 % (0,4 a 1,0) | 96,0 ± 1,6 % | 2,6 ± 0,2 | 0,024 (0,067) |
| w = 5,0 | 8,6 ± 0,2 | 20,1 % (17,6 a 22,6) | 59,4 ± 4,2 % | 3,8 ± 0,3 | 0,019 (0,031) |

Com w = 0, o A\* é o UCS. Com w até 1, a heurística nunca exagera e o custo é o menor.

![Nós e custo do A* conforme o peso da heurística](../figuras/e2_peso.png)

## E3. Quanto poupam os cortes alfa-beta?

200 cidades a meio de uma partida, sementes 0 a 199. Cada uma é analisada com e sem cortes. Os nós são estados visitados numa jogada do rival, sem o limite de estados do jogo. Os tempos foram medidos com vários processos ao mesmo tempo: servem para comparar entre si.

**Com e sem cortes**

| Jogadas à frente | Nós sem cortes | Nós com cortes | Poupa, por cidade | Do pior ao melhor caso | ms sem (percentil 90) | ms com (percentil 90) | Mesmo valor |
|---|--:|--:|--:|--:|--:|--:|--:|
| 1 | 7 ± 0 | 7 ± 0 | 0 ± 0 % | 0 a 0 % | 16 (37) | 16 (39) | 200 de 200 |
| 2 | 64 ± 4 | 30 ± 2 | 45 ± 3 % | 0 a 61 % | 179 (627) | 105 (425) | 200 de 200 |
| 3 | 492 ± 33 | 154 ± 11 | 59 ± 3 % | 0 a 81 % | 1 940 (4 999) | 648 (1 910) | 200 de 200 |

![Estados visitados pelo Minimax com e sem cortes alfa-beta](../figuras/e3_cortes.png)

## E4. Que técnica de CSP mais ajuda?

200 planos de 4 edifícios sorteados, em cidades a meio de partidas ao acaso. Semente 1. O OR-Tools é o árbitro: 110 têm solução e 90 não. Desiste-se ao fim de 20 000 nós, e isso conta como errado.

**Planos com solução**

| Técnica | Nós, média | Nós, mediana | Retrocessos | Mediana ms (percentil 90) | Respostas certas |
|---|--:|--:|--:|--:|--:|
| simples | 8,9 ± 0,3 | 9 | 0,0 ± 0,0 | 0,06 (0,08) | 110 de 110 (97 a 100 %) |
| + MRV | 9,1 ± 0,4 | 10 | 0,0 ± 0,0 | 0,03 (0,05) | 110 de 110 (97 a 100 %) |
| + FC | 4,0 ± 0,0 | 4 | 0,0 ± 0,0 | 0,72 (1,35) | 110 de 110 (97 a 100 %) |
| + AC-3 | 4,0 ± 0,0 | 4 | 0,0 ± 0,0 | 2,61 (5,98) | 110 de 110 (97 a 100 %) |
| MRV + FC | 4,0 ± 0,0 | 4 | 0,0 ± 0,0 | 0,81 (1,48) | 110 de 110 (97 a 100 %) |
| todas | 4,0 ± 0,0 | 4 | 0,0 ± 0,0 | 3,42 (6,54) | 110 de 110 (97 a 100 %) |
| conflitos mínimos | 2,2 ± 2,0 | 0 | – | 0,02 (0,66) | 110 de 110 (97 a 100 %) |
| OR-Tools | – | – | – | 41,79 (84,21) | 110 de 110 (97 a 100 %) |

**Planos sem solução**

| Técnica | Nós, média | Nós, mediana | Retrocessos | Mediana ms (percentil 90) | Respostas certas |
|---|--:|--:|--:|--:|--:|
| simples | 2 581,5 ± 1 234,5 | 99 | 2 199,1 ± 1 063,4 | 0,22 (47,29) | 83 de 90 (85 a 96 %) |
| + MRV | 22,1 ± 7,8 | 0 | 0,0 ± 0,0 | 0,01 (0,20) | 90 de 90 (96 a 100 %) |
| + FC | 65,0 ± 9,8 | 97 | 0,0 ± 0,0 | 0,18 (5,59) | 90 de 90 (96 a 100 %) |
| + AC-3 | 31,4 ± 9,6 | 0 | 0,0 ± 0,0 | 0,13 (1,65) | 90 de 90 (96 a 100 %) |
| MRV + FC | 22,1 ± 7,8 | 0 | 0,0 ± 0,0 | 0,00 (0,20) | 90 de 90 (96 a 100 %) |
| todas | 22,1 ± 7,8 | 0 | 0,0 ± 0,0 | 0,11 (1,64) | 90 de 90 (96 a 100 %) |
| conflitos mínimos | 68,9 ± 19,7 | 0 | – | 0,00 (81,88) | 0 de 90 (0 a 4 %) |
| OR-Tools | – | – | – | 25,17 (46,33) | 90 de 90 (96 a 100 %) |

Nos conflitos mínimos contam-se valores mudados, até 200. O tempo do OR-Tools inclui construir o modelo.

![Nós experimentados por cada ajuda do CSP](../figuras/e4_csp.png)

## E5. Que modelo classifica melhor o estilo do jogador?

Treino com semente 16. Teste com 480 partidas de uma família de jogadores que o treino nunca viu e 456 de famílias conhecidas. O intervalo do F1 macro vem de 1000 sorteios das partidas de teste. Não conta a sorte do treino, que se fez uma vez. Escolhe-se quem melhor prevê uma família deixada de fora do treino: ganhou Regressão logística.

**F1 macro, família nova**

| Modelo | Turno 5 | Turno 10 | Turno 15 |
|---|--:|--:|--:|
| Regressão logística | 0,81 (0,77 a 0,84) | 0,82 (0,79 a 0,85) | 0,82 (0,78 a 0,85) |
| Árvore de decisão | 0,68 (0,64 a 0,71) | 0,66 (0,62 a 0,69) | 0,68 (0,64 a 0,72) |
| MLP | 0,83 (0,79 a 0,86) | 0,82 (0,78 a 0,86) | 0,79 (0,76 a 0,83) |
| Referência | 0,10 (0,09 a 0,11) | 0,10 (0,09 a 0,11) | 0,10 (0,09 a 0,11) |

**F1 macro, famílias conhecidas**

| Modelo | Turno 5 | Turno 10 | Turno 15 |
|---|--:|--:|--:|
| Regressão logística | 0,60 (0,56 a 0,64) | 0,71 (0,67 a 0,75) | 0,71 (0,67 a 0,75) |
| Árvore de decisão | 0,55 (0,50 a 0,59) | 0,62 (0,58 a 0,66) | 0,67 (0,63 a 0,71) |
| MLP | 0,61 (0,56 a 0,65) | 0,71 (0,67 a 0,75) | 0,73 (0,69 a 0,77) |
| Referência | 0,10 (0,09 a 0,11) | 0,10 (0,09 a 0,11) | 0,10 (0,09 a 0,11) |

**Regressão logística contra os outros, turno 10, família nova**

| Contra | Diferença de F1 | Intervalo | Há diferença? |
|---|--:|--:|--:|
| Árvore de decisão | +0,163 | +0,127 a +0,202 | sim |
| MLP | −0,001 | −0,020 a +0,018 | não |
| Referência | +0,720 | +0,686 a +0,755 | sim |

![F1 dos modelos por turno e matriz de confusão](../figuras/e5_classificador.png)

## E6. Que agente joga melhor?

2000 partidas: 100 começos por par, sementes 0 a 99, cada um jogado dos dois lados. O treino do Q-learning não viu nenhum. Vencer é ter o IDS mais alto no fim. O intervalo das vitórias é o de Wilson.

**Par a par**

| Par | Vence | Intervalo de Wilson | Margem por começo | Vitórias / empates / derrotas | IDS médio | Diferença de IDS |
|---|--:|--:|--:|--:|--:|--:|
| Minimax contra Utilidade | 71,0 % | 64,4 a 76,8 | ± 7,5 | 142 / 1 / 57 | 89,9 contra 86,1 | 3,8 ± 1,7 |
| Minimax contra Q-learning | 83,0 % | 77,2 a 87,6 | ± 6,6 | 166 / 3 / 31 | 89,4 contra 77,8 | 11,6 ± 4,4 |
| Minimax contra Reactivo | 95,0 % | 91,0 a 97,3 | ± 3,6 | 190 / 0 / 10 | 89,6 contra 76,2 | 13,4 ± 4,2 |
| Minimax contra Aleatório | 99,5 % | 97,2 a 99,9 | ± 1,0 | 199 / 1 / 0 | 87,6 contra 24,7 | 62,9 ± 4,5 |
| Utilidade contra Q-learning | 75,5 % | 69,1 a 80,9 | ± 8,3 | 151 / 0 / 49 | 85,9 contra 78,2 | 7,7 ± 3,5 |
| Utilidade contra Reactivo | 89,5 % | 84,5 a 93,0 | ± 5,6 | 179 / 3 / 18 | 86,1 contra 76,3 | 9,8 ± 3,2 |
| Utilidade contra Aleatório | 100,0 % | 98,1 a 100,0 | ± 0,0 | 200 / 0 / 0 | 84,8 contra 25,4 | 59,4 ± 4,5 |
| Q-learning contra Reactivo | 61,0 % | 54,1 a 67,5 | ± 9,0 | 122 / 12 / 66 | 78,3 contra 75,7 | 2,6 ± 1,3 |
| Q-learning contra Aleatório | 94,0 % | 89,8 a 96,5 | ± 4,5 | 188 / 2 / 10 | 73,7 contra 25,7 | 48,0 ± 6,0 |
| Reactivo contra Aleatório | 96,0 % | 92,3 a 98,0 | ± 3,9 | 192 / 0 / 8 | 73,2 contra 24,8 | 48,4 ± 6,0 |

O intervalo de Wilson trata as duas partidas do mesmo começo como independentes. A margem por começo não, e por isso costuma ser maior.

**Classificação**

| Agente | Vence, no total | IDS médio | ms por jogada (percentil 90) |
|---|--:|--:|--:|
| Minimax | 87,1 % | 89,1 ± 0,7 | 720,8 (1 272,1) |
| Utilidade | 73,4 % | 85,7 ± 1,7 | 51,8 (173,8) |
| Q-learning | 48,8 % | 77,0 ± 4,7 | 4,2 (18,4) |
| Reactivo | 35,8 % | 75,3 ± 4,5 | 4,8 (21,6) |
| Aleatório | 2,2 % | 25,2 ± 4,7 | não medido |

O tempo é a mediana de cada partida, com vários processos ao mesmo tempo.

![Vitórias e margem de IDS em cada par de agentes](../figuras/e6_torneio.png)

![Curva de aprendizagem do Q-learning](../figuras/e6_torneio_curva_q.png)

## E7. A adaptação ao jogador funciona?

600 partidas contra o Minimax, com o mapa vazio no começo: 100 por linha, sementes 0 a 99. O mesmo jogador simulado joga com e sem adaptação. O Fraco faz 70 % das jogadas ao acaso, o Médio 20 %, e o Forte procura o maior IDS. A margem é o IDS do jogador menos o do rival.

**O resultado com e sem adaptação**

| Jogador | Margem sem | Margem com | Diferença, partida a partida | Vence sem | Vence com |
|---|--:|--:|--:|--:|--:|
| Fraco | −31,0 ± 4,3 | −18,0 ± 4,7 | +13,0 ± 1,6 | 5 de 100 | 23 de 100 (16 a 32 %) |
| Médio | −18,7 ± 3,3 | −8,6 ± 3,7 | +10,1 ± 2,1 | 14 de 100 | 32 de 100 (24 a 42 %) |
| Forte | −13,0 ± 1,6 | −6,9 ± 2,7 | +6,1 ± 2,3 | 3 de 100 | 31 de 100 (23 a 41 %) |

**O que a adaptação decidiu**

| Jogador | Desafio D no fim | Acaba com o rival Calmo / Normal / Forte | Alvo médio das missões | Cumpridas |
|---|--:|--:|--:|--:|
| Fraco | 0,15 ± 0,05 | 81 / 9 / 10 | 23 | 52 de 293 (18 %) |
| Médio | 0,31 ± 0,08 | 58 / 16 / 26 | 34 | 46 de 304 (15 %) |
| Forte | 0,44 ± 0,07 | 33 / 39 / 28 | 43 | 9 de 300 (3 %) |

![Margem com e sem adaptação, e desafio no fim](../figuras/e7_adaptacao.png)
