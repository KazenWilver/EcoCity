# EcoCity: plano do projecto

**Disciplina:** Inteligência Artificial, ISPTEC
**Docente:** Bongo Cahisso
**Tema:** n.º 16, EcoCity – Constrói uma Cidade Sustentável
**Autor:** Willfredy Vieira Dias (projecto individual)
**Cotação:** 20 pontos

Este documento diz o que vamos construir, porquê, por que ordem e como sabemos que cada parte está pronta. **Regra de ouro: não se começa uma parte sem a anterior passar na sua porta de saída.**

## Índice

1. [O jogo em resumo](#1-o-jogo-em-resumo)
2. [O que o enunciado exige](#2-o-que-o-enunciado-exige)
3. [Regras do jogo](#3-regras-do-jogo)
4. [A Inteligência Artificial](#4-a-inteligência-artificial)
5. [Arquitectura e tecnologias](#5-arquitectura-e-tecnologias)
6. [Como trabalhamos](#6-como-trabalhamos)
7. [As partes do projecto](#7-as-partes-do-projecto)
8. [Experiências para o relatório](#8-experiências-para-o-relatório)
9. [Preparação da defesa](#9-preparação-da-defesa)
10. [Riscos e ordem de corte](#10-riscos-e-ordem-de-corte)
11. [Decisões fechadas](#11-decisões-fechadas)

---

## 1. O jogo em resumo

> Duas cidades partilham o mesmo rio. Cada uma tem um presidente. Ganha quem construir a cidade mais **equilibrada**, mas, se o rio morrer, perdem os dois.

- **Género:** estratégia por turnos, em 2D, vista isométrica.
- **Modos:** humano contra o computador, computador contra computador, e cooperativo (humano e IA juntos).
- **Duração:** 20 turnos por jogador, com uma acção em cada turno. No jogo livre escolhe-se 10, 20, 30 ou 40.
- **Cenário:** cidade fictícia inspirada na costa angolana: rio, mangal, época seca (cacimbo), paragens de candongueiro.
- **Conselheiro:** o Willfredy, com o nome do autor do projecto. Explica por que razão algo corre mal.
- **Competência que ensina:** pensamento sistémico, isto é, perceber que habitação, energia, água, transportes e ambiente dependem uns dos outros. Liga ao ODS 11 (cidades sustentáveis).

**O que o torna diferente:**

1. **Bem comum.** O rio é partilhado: poluir dá vantagem imediata e pode destruir a partida dos dois. Há competição sem violência.
2. **O equilíbrio compensa.** A pontuação penaliza a pior área, por isso não se ganha a maximizar uma só.
3. **Raio-X da IA.** Um painel mostra, em cada jogada, os factos, as regras, a pesquisa e a previsão que levaram à decisão.

---

## 2. O que o enunciado exige

### 2.1 Decisão de âmbito

**Os cinco domínios são obrigatórios neste projecto.** É a leitura mais exigente do enunciado ("os cinco domínios devem estar presentes") e a decisão está fechada.

### 2.2 Rastreio dos requisitos

| # | Requisito | Onde fica no EcoCity | Parte |
|---|---|---|:-:|
| R1 | Jogo digital funcional e interactivo | Jogo completo em Pygame | 1, 2, 10 |
| R2 | Desafios progressivos, níveis, pontuação | 5 níveis e índice IDS | 1, 10 |
| R3 | Objectivo educativo | Equilíbrio urbano, explicado pelo Willfredy | 6, 10 |
| R4 | Agentes inteligentes | Cidadãos autónomos e presidente rival | 4, 7 |
| R5 | Algoritmo de pesquisa | BFS, DFS, UCS, Gulosa, A\*, Minimax | 3, 7 |
| R6 | CSP com variáveis, domínios e restrições | Plano urbano do rival e geração de níveis | 5 |
| R7 | Regras, factos e inferência | Motor próprio e base de regras | 6 |
| R8 | Modelo que aprende | Classificador de estilo e Q-learning | 8, 9 |
| R9 | Adaptação aos resultados | Desafio e missões mudam com o jogador | 8 |
| R10 | Modo jogador | Humano contra o rival | 2, 7 |
| R11 | Modo demonstração | Dois agentes jogam entre si | 7 |
| R12 | Explicar onde, como e porquê | Raio-X da IA e relatório | 5 a 9, 13 |
| R13 | Extra do tema: cidadãos com necessidades diferentes | 4 perfis de cidadão | 4 |
| R14 | Sem violência; não só perguntas e respostas | Competição por qualidade urbana | 1 |
| R15 | "Ideia surpresa": jogos cooperativos com IA | Modo cooperativo Salvar o Rio | 10 |
| R16 | "Ideia surpresa": mundo educativo personalizado | Nível 5 gerado a partir do perfil do jogador | 10 |

### 2.3 Grelha de avaliação

Usamos a **"Nova grelha de avaliação" (secção 3 do PDF)**: é a que separa os cinco domínios e a que aparece nos dois infográficos do professor.

| Critério | Pontos | Em 20 valores | Prova que vamos apresentar |
|---|:-:|:-:|---|
| Criatividade e valor educativo | 10 | 2 | Rio partilhado, IDS, modo cooperativo, contexto angolano |
| Agentes inteligentes | 10 | 2 | Tabela PEAS, cidadãos, rival, torneio |
| Algoritmos de pesquisa | 15 | 3 | Comparação de 5 algoritmos e do Minimax com e sem cortes |
| Satisfação de restrições | 15 | 3 | Resolvedor próprio, medido e confrontado com OR-Tools |
| Agentes lógicos e inferência | 15 | 3 | Motor próprio e árvore "Porquê?" |
| Aprendizagem automática | 15 | 3 | Treino reprodutível, três modelos comparados, Q-learning |
| Interface, jogabilidade e funcionamento | 10 | 2 | 5 níveis, tutorial, teste com pessoas |
| Testes, relatório e defesa individual | 10 | 2 | Testes, 7 experiências, guião de defesa |
| **Total** | **100** | **20** | |

O PDF traz ainda uma segunda grelha (secção 6), que junta CSP e lógica e dá 20 pontos à aprendizagem automática e 20 a testes, relatório e defesa. Não a seguimos, mas nada do que ela pede fica por fazer.

### 2.4 O que se entrega

| Entregável | Conteúdo | Parte |
|---|---|:-:|
| Código | Repositório com histórico, testes e `README` | 0 a 13 |
| Executável | Pasta para Windows que corre sem instalar Python | 10, 12, 13 |
| Relatório | PDF, com experiências e limitações | 11, 13 |
| Vídeo | Demonstração narrada dos três modos e do Raio-X | 13 |
| Apresentação | Diapositivos e guião da defesa | 13 |

---

## 3. Regras do jogo

### 3.1 Mapa

Grelha de **20 × 12** casas:

| Colunas | Zona | Quem constrói |
|---|---|---|
| 1 a 8 | Distrito do jogador 1 (96 casas) | Jogador 1 |
| 9 | Margem esquerda (12 casas) | Qualquer um |
| 10 e 11 | Rio | Ninguém |
| 12 | Margem direita (12 casas) | Qualquer um |
| 13 a 20 | Distrito do jogador 2 (96 casas) | Jogador 2 |

Uma ponte já construída liga as margens. As margens são disputadas: um mangal ali recupera o rio, mas ocupar a casa também a nega ao adversário.

### 3.2 Um turno

1. O jogador 1 faz **uma acção**: construir, melhorar, demolir ou poupar.
2. O jogador 2 faz o mesmo.
3. A cidade vive: cidadãos deslocam-se, consome-se água e energia, a poluição espalha-se, cobram-se impostos.
4. Pode ocorrer um evento (chuva, neve, seca, avaria, festa do bairro).
5. Actualizam-se os indicadores e verifica-se se a partida acabou.

**Construir inclui a estrada.** O jogo calcula a ligação mais barata à rede viária e soma-a ao custo. O jogador não desenha estradas à mão, e a pesquisa passa a ser parte necessária do jogo.

### 3.3 Edifícios (valores iniciais)

| Edifício | Custo | Manut. | Energia | Água | Moradores | Empregos | Poluição |
|---|--:|--:|--:|--:|--:|--:|--:|
| Habitação | 60 | 1 | −2 | −2 | +4 | 0 | 0 |
| Comércio | 80 | 2 | −2 | −1 | 0 | 4 | 0 |
| Indústria | 100 | 2 | −4 | −3 | 0 | 10 | +6 |
| Central a gasóleo | 90 | 4 | +16 | 0 | 0 | 1 | +8 |
| Parque solar | 160 | 1 | +10 | 0 | 0 | 1 | 0 |
| Estação de água (ETA) | 120 | 3 | −2 | +14 | 0 | 1 | 0 |
| Parque ou mangal | 50 | 1 | 0 | −1 | 0 | 0 | −4 |
| Escola | 90 | 3 | −2 | −1 | 0 | 2 | 0 |
| Clínica | 110 | 3 | −2 | −1 | 0 | 2 | 0 |
| Paragem | 40 | 2 | −1 | 0 | 0 | 1 | 0 |
| Centro de reciclagem | 100 | 3 | −2 | −1 | 0 | 3 | −5 |

Economia inicial: **350 moedas**; por turno, **+2 por morador** e **+4 por morador empregado**; rendimento de **+70 por indústria** e **+15 por centro de reciclagem**; estrada a 5 por casa. Até à Parte 12 eram 600 moedas, +3 e +10, sem rendimento (`DECISOES.md`, 18.3).

**Verificação já feita.** Uma cidade completa de 20 edifícios (6 habitações, 2 comércios, 1 indústria, 1 central, 2 solares, 2 ETA, 2 parques e 1 de cada um dos restantes) custa 1710 moedas e fecha com saldo positivo: energia +5, água +6, 24 moradores, 31 empregos. Numa simulação simplificada (sem mapa, 10 moedas de estrada por edifício, 4000 partidas), uma boa ordem de construção completa os 20, e construir ao acaso fica em média nos 6,5. Ou seja, é possível mas exige decidir bem. A calibração final é na Parte 10, já com o simulador real.

### 3.4 Pontuação: Índice de Desenvolvimento Sustentável (IDS)

Seis indicadores de 0 a 100, os seis que o enunciado nomeia:

| Indicador | Como se mede |
|---|---|
| Habitação | Lugares em casas ÷ procura de habitação do turno |
| Transportes | Média, por cidadão, de quão curto é o trajecto diário; quem saiu conta zero |
| Água | Oferta ÷ procura; a oferta desce se o rio estiver degradado |
| Energia | Oferta ÷ procura, com bónus pela fracção renovável |
| Espaços verdes | 60 % qualidade do ar nas habitações + 40 % cobertura verde |
| Qualidade de vida | Utilidade média dos cidadãos; quem saiu conta zero (ver `DECISOES.md`, secção 9.7) |

```text
IDS = 0,7 × média(indicadores) + 0,3 × mínimo(indicadores)
```

Exemplo: cinco áreas a 90 e uma a 20 dão **60,8**. As seis a 75 dão **75**. O equilíbrio ganha.

### 3.5 Fim da partida

- **Vitória:** maior IDS no fim, com o objectivo do nível cumprido.
- **Derrota individual:** três turnos seguidos com saldo negativo.
- **Derrota comum:** a saúde do rio (0 a 100) chega a zero.

### 3.6 Modos

| Modo | Quem joga | Para quê |
|---|---|---|
| **Jogador** (obrigatório) | Humano contra a IA | Jogar e aprender |
| **Demonstração** (obrigatório) | IA contra IA | Observar e analisar decisões |
| **Cooperativo: Salvar o Rio** (extra) | Humano e IA juntos | O rio começa degradado; ganham os dois ou nenhum |

No cooperativo, a equipa vale o que valer a cidade mais fraca: `min(IDS1, IDS2) + λ·saúde do rio`. A pesquisa é a mesma, mas o parceiro passa a **maximizar** o objectivo comum em vez de o minimizar. Mostra bem que o comportamento do agente vem da medida de desempenho.

### 3.7 Níveis

| Nível | Nome | O que ensina | Turnos | IA do rival |
|:-:|---|---|:-:|---|
| 1 | Bairro Novo | Casas, água e energia (tutorial) | 10 | Aleatório |
| 2 | Hora de Ponta | Transportes e distância ao trabalho | 15 | Utilidade |
| 3 | Rio Partilhado | Poluição e bem comum | 20 | Minimax, profundidade 1 |
| 4 | Cacimbo | Escassez de água e eventos | 20 | Minimax, profundidade 1, e missões adaptadas |
| 5 | Cidade Equilibrada | Tudo; mundo gerado conforme o perfil do jogador | 20 | Minimax com profundidade adaptativa até 3 |

**Nota da Parte 7.** Com profundidade 2, o Minimax joga quase igual ao de Utilidade (`DECISOES.md`, 12.4). O rival usa 3. A profundidade de cada nível decide-se na Parte 10.

**Nota da Parte 10.** O nível 1 tinha o Reactivo e saía mais difícil do que o 2: passou a Aleatório. O que separa os níveis 2 a 5 é a **folga**, os pontos que o rival aceita perder (`DECISOES.md`, 15.1).

---

## 4. A Inteligência Artificial

### 4.1 Como as técnicas se ligam

Cada técnica resolve um problema que as outras não resolvem. Esta é a sequência de uma jogada do rival:

```mermaid
flowchart LR
    A[Percepção do estado] --> B[Lógica: que problemas há?]
    B --> C[CSP: onde é válido construir?]
    C --> D[Minimax: qual a melhor jogada?]
    E[Classificador: estilo do jogador] --> D
    F[Q-learning: que área priorizar?] --> C
    D --> G[A*: ligar à estrada e executar]
    G --> H[Registo no Raio-X]
```

| Passo | Pergunta | Técnica | Porquê esta |
|---|---|---|---|
| 1 | O que está mal e porquê? | Lógica | Dá uma razão explicável, não só um número |
| 2 | Que localizações são válidas? | CSP | Colocar 4 edifícios em 96 casas dá 96⁴ ≈ 85 milhões de combinações |
| 3 | Qual resiste à resposta do adversário? | Minimax | Há um adversário com interesses opostos |
| 4 | O que fará este adversário? | Classificação | O estilo não se vê directamente, infere-se do histórico |
| 5 | Que prioridade rende a longo prazo? | Q-learning | O efeito de uma escolha só aparece muitos turnos depois |
| 6 | Por onde passa a estrada? | A\* | Caminho de menor custo com garantia de óptimo |

### 4.2 Domínio 1: agentes

**Ambiente do ponto de vista do rival:** totalmente observável quanto à cidade, estocástico (eventos), sequencial, estático durante a decisão (por turnos), discreto e multiagente. O **estilo** do adversário não é observável, e é por isso que se usa um classificador.

| | Cidadão | Presidente rival |
|---|---|---|
| **Desempenho** | Satisfação própria | IDS próprio menos IDS adversário, com o rio vivo |
| **Ambiente** | Bairro, estradas, serviços | Mapa inteiro e finanças |
| **Actuadores** | Ir a um local, ficar em casa, mudar de casa, sair da cidade | Construir, demolir, poupar |
| **Sensores** | Trajecto, ar, água, luz e serviços perto de casa | Estado completo e histórico de jogadas |
| **Tipo** | Baseado em utilidade, com estado interno | Utilidade com pesquisa; versão com aprendizagem |

**Perfis de cidadão** (pesos da utilidade, soma 1):

| Perfil | Trajecto | Ar e verde | Serviços | Emprego | Água e luz |
|---|:-:|:-:|:-:|:-:|:-:|
| Estudante | 0,30 | 0,15 | 0,35 | 0,00 | 0,20 |
| Trabalhador | 0,30 | 0,10 | 0,10 | 0,35 | 0,15 |
| Idoso | 0,15 | 0,25 | 0,40 | 0,00 | 0,20 |
| Família | 0,15 | 0,25 | 0,25 | 0,15 | 0,20 |

**Agentes disponíveis no modo demonstração**, para comparar arquitecturas dadas na aula: Aleatório (referência), Reactivo simples, Utilidade (olha um passo), Minimax e Q-learning.

### 4.3 Domínio 2: pesquisa

**a) Caminhos.** Uma só função com cinco estratégias: BFS, DFS, UCS, Gulosa e A\*. Usos: trajecto dos cidadãos e ligação de cada edifício novo à rede viária.

- Custo dos cidadãos: estrada 2; estrada servida por paragem 1.
- Custo da construção: estrada existente 1; casa vazia 3. O caminho vai até à entrada da ponte. (Era 10; mudou na Parte 3, ver `DECISOES.md`, secção 8.4.)
- Heurística: `h(n) = distância de Manhattan × custo mínimo de um passo`. É 1 na construção; nos cidadãos é 2, ou 1 se a cidade tiver paragens. É admissível e consistente, logo o A\* é óptimo.
- Parâmetro para a defesa: `f(n) = g(n) + w·h(n)`. Com `w = 0` é UCS, com `w = 1` é A\*, com `w > 1` expande normalmente menos nós mas perde a garantia de óptimo.

**b) Decisão com adversário.** Minimax com cortes alfa-beta.

- Avaliação: `(IDS próprio − IDS adversário) + λ·saúde do rio`, com penalização se o saldo ficar negativo.
- Só entram as `k = 8` melhores candidatas. Com profundidade 3 são no máximo 8³ = 512 folhas.
- Durante a pesquisa os eventos ficam congelados e o trajecto é estimado por Manhattan, para ser rápido. **É uma aproximação e deve constar do relatório.**
- O limite é em **nós visitados**, não em segundos, para que a mesma partida dê sempre a mesma jogada em qualquer computador.

### 4.4 Domínio 3: CSP

**Problema:** colocar os próximos 4 edifícios do plano do rival.

- **Variáveis:** `X1 … X4`, um edifício cada, com tipo já escolhido.
- **Domínios:** casas livres do distrito e das margens.

| Restrição | Tipo |
|---|---|
| Duas construções não ocupam a mesma casa, nem a rua uma da outra | Binária |
| Indústria e central a pelo menos 3 casas de habitação e escola | Binária e unária |
| Escola a 5 casas ou menos de alguma habitação | Unária ou binária |
| Clínica a 6 casas ou menos de alguma habitação | Unária ou binária |
| ETA a 2 casas ou menos do rio | Unária |
| Cada edifício consegue ligar-se à estrada | Unária |
| Custo total dentro do orçamento previsto | Global |

**Resolvedor próprio:** *backtracking* com MRV, *forward checking* e AC-3, cada um ligável em separado para se medir o efeito. **Conflitos mínimos** serve de comparação. O OR-Tools, sugerido pelo professor, entra como **árbitro**: nos testes e na experiência E4 confirma se há ou não solução.

**Três usos reais:** plano do rival, dica "onde construir?" ao jogador, e geração do mundo personalizado do nível 5 com garantia de que tem solução.

### 4.5 Domínio 4: agente lógico

Motor próprio de regras na forma `premissas → conclusão`, com variáveis e **unificação**. Usa **encadeamento para a frente** para deduzir e guarda as premissas de cada facto, para responder a "Porquê?".

A percepção transforma números em factos, por exemplo energia abaixo da procura → `Defice(energia, d1)`. Exemplo de cadeia:

```text
R1  ArFraco(h) ∧ Perto(h, f) ∧ Poluente(f)       → ArPoluido(h)
R2  ArPoluido(h) ∧ Falta(parque, h)              → RiscoSaude(h)
R3  RiscoSaude(h) ∧ Falta(clinica, h)            → Urgente(clinica, h)
R4  Defice(energia, d) ∧ PoluicaoAlta(d)         → Recomenda(parque_solar, d)
R5  Defice(agua, d) ∧ RioDegradado(rio)          → Recomenda(parque, rio)
```

- **Meta:** 20 regras ou mais, com cadeias de 3 níveis ou mais.
- **Dois utilizadores:** o Willfredy explica ao jogador; o rival usa `Urgente` e `Recomenda` para escolher os tipos de edifício que entram no CSP.
- `Falta(parque, h)` e `Falta(clinica, h)` são factos calculados pela percepção, o que evita negação dentro do motor. (Os nomes e a R1 mudaram na Parte 6, ver `DECISOES.md`, secção 11.8.)

### 4.6 Domínio 5: aprendizagem automática

**a) Classificador do estilo do jogador (obrigatório).**

- **Classes:** Industrialista, Ecologista, Social, Equilibrado.
- **Entradas:** fracção de acções por categoria, saldo médio, poluição média, número de demolições, pior indicador. Nunca o resultado final, para não haver fuga de informação.
- **Dados:** 2000 partidas simuladas por agentes com estilo conhecido e ruído nas decisões, com registo nos turnos 5, 10 e 15. Somam-se partidas humanas: antes de jogar, a pessoa recebe uma **carta secreta de estilo**, o que dá a etiqueta verdadeira.
- **Modelos comparados:** árvore de decisão, regressão logística e MLP pequeno (Cap. VII), contra uma referência que responde sempre a classe mais comum.
- **Rigor:** divisão treino, validação e teste **por partida**, nunca por registo; escalador ajustado só com o treino; teste com variantes de agentes que o treino não viu.
- **Efeito no jogo:** a previsão ordena as jogadas que o Minimax espera do adversário e escolhe as missões, que apontam à área que o jogador descura.
- **Limitação a assumir:** os dados são sobretudo sintéticos. Os resultados com humanos são apresentados à parte.

**b) Q-learning do rival (recomendado).**

- **Estado discretizado:** saldo (3) × défice de energia (2) × défice de água (2) × poluição (3) × falta de habitação (2) × fase da partida (3) = **216 estados**.
- **Acções (7):** prioridade a habitação, emprego, energia, água, mobilidade, verde ou serviços. São **1512 pares**, tamanho que cabe numa tabela.
- **Ambiente:** o simulador fica exposto com a interface do Gymnasium (`reset`, `step`), sugerido pelo professor.
- **Recompensa:** variação da diferença de IDS em cada turno, com penalização por falência ou morte do rio.
- **Treino:** partidas sem interface, com ε a diminuir. Base teórica: o mini tutorial do professor.
- **Mudou na Parte 9:** a tabela só escolhe entre as áreas em que a lógica diz que falta algo (`DECISOES.md`, 14.3).

**c) Adaptação.** O desafio `D` (0 a 1) sobe ou desce conforme o IDS do jogador face ao do rival (até à Parte 12, face a uma curva de referência). Usa **histerese**, como no exercício da ventoinha, para não oscilar. `D` altera a profundidade do Minimax e a folga com que escolhe a jogada (`DECISOES.md`, 13.8), e o alvo das missões. A frequência de eventos fica para a Parte 10. É uma regra, não um modelo, e assim será apresentada. O perfil do jogador fica guardado entre partidas.

### 4.7 Raio-X da IA

Cada decisão gera um `RegistoDecisao` com: factos percebidos, regras disparadas, soluções e retrocessos do CSP, candidatas com valor do Minimax, nós visitados e cortados, estilo previsto com probabilidades e jogada escolhida. O painel lê este registo. É a resposta directa à exigência de mostrar "onde, como e por que razão".

---

## 5. Arquitectura e tecnologias

### 5.1 Tecnologias

| Peça | Escolha | Razão |
|---|---|---|
| Linguagem | Python 3.12 | Usada na disciplina; já instalada |
| Jogo | **Pygame** 2.6 | Sugerida; indicada para o tema |
| Aprendizagem | **scikit-learn** | Sugerida; indicada para o tema |
| Ambiente de reforço | **Gymnasium** | Sugerida; interface padrão para o Q-learning |
| Árbitro dos caminhos | **NetworkX** | Sugerida; confirma nos testes o custo óptimo |
| Árbitro do CSP | **OR-Tools** | Sugerida; confirma nos testes se há solução |
| Dados e gráficos | NumPy, pandas, matplotlib | Experiências e relatório |
| Testes e qualidade | pytest, Ruff | Padrão em Python |
| Executável | PyInstaller | Entrega para Windows |
| Pesquisa, CSP, lógica, Q-learning | **Código próprio** | É o que se avalia e se tem de explicar |

**A regra:** os algoritmos avaliados são escritos por nós; as bibliotecas provam que estão certos. NetworkX, OR-Tools e as de gráficos são só de desenvolvimento e não vão no executável.

**Sugeridas e não usadas:** TensorFlow (o MLP do scikit-learn chega para esta dimensão e o executável fica muito mais leve); OpenCV e YOLO (não há imagens a reconhecer); NLTK e spaCy (não há texto livre a interpretar); Folium e GeoPandas (o mapa é fictício).

### 5.2 Estrutura, segundo a arquitectura de referência do enunciado

```text
ecocity/
  nucleo/          estado, mapa, edifícios, simulação, indicadores, eventos, níveis   (módulo 2)
  agentes/         percepção, cidadão, presidentes, registo de decisões               (módulo 3)
  pesquisa/        BFS, UCS, Gulosa, A*, Minimax                                      (módulo 4)
  logica/          termos, unificação, motor, regras                                  (módulo 4)
  csp/             problema, resolvedor, plano urbano, gerador de níveis              (módulo 4)
  aprendizagem/    dados, treino, classificador, Q-learning, adaptação                (módulo 5)
  interface/       ecrãs, mapa, painéis, Raio-X, som                                  (módulo 1)
config/            jogo.toml, ia.toml
scripts/           gerar dados, treinar, torneio, experiências
modelos/           modelos treinados e respectivas métricas
dados/             conjuntos de dados pequenos e reprodutíveis
testes/            um ficheiro por módulo
ferramentas/       receita das imagens do jogo; não é precisa para jogar
docs/              plano, decisões explicadas, relatório, figuras, guião de defesa
```

### 5.3 Regras de arquitectura

1. **Só `interface/` importa Pygame.** O resto corre sem janela, o que permite treinar e testar depressa. Um teste automático verifica isto.
2. **O estado muda só por `aplicar_accao(estado, accao)`** e a função devolve um estado novo. O Minimax precisa disto para simular sem estragar a partida.
3. **Todo o acaso vem de uma semente.** Mesma semente e mesmas acções dão a mesma partida.
4. **Parâmetros em `config/*.toml`,** nunca perdidos no código. É o que se altera ao vivo na defesa.

---

## 6. Como trabalhamos

### 6.1 Git

- **`main`** está sempre a funcionar. Cada parte tem o seu ramo, por exemplo `parte-03-pesquisa`.
- **Um commit = uma mudança lógica** com os testes a passar. Commits pequenos e frequentes.
- **Mensagens** no formato *Conventional Commits*, em português e no imperativo:

| Prefixo | Quando |
|---|---|
| `feat` | Funcionalidade nova |
| `fix` | Correcção de erro |
| `test` | Testes |
| `docs` | Documentação |
| `refactor` | Reorganizar sem mudar comportamento |
| `perf` | Desempenho |
| `chore` | Configuração e manutenção |

Exemplo: `feat(pesquisa): adiciona A* com heurística de Manhattan`

- **Fecho de uma parte:** `git merge --no-ff` para `main` e etiqueta, por exemplo `v0.3-pesquisa`. Se algo falhar, há sempre uma versão boa para mostrar.
- **Autoria:** cada commit fica só em nome de quem o fez, sem linhas de co-autoria.
- **Fora do repositório:** materiais do professor, apontamentos pessoais, ambiente virtual e ficheiros temporários.

### 6.2 Porta de saída comum

Além dos critérios próprios, **todas** as partes exigem:

- [ ] `pytest` passa por completo
- [ ] O jogo arranca sem erros (a partir da Parte 2)
- [ ] O autor consegue explicar o código da parte sem o ler
- [ ] [`docs/DECISOES.md`](DECISOES.md) actualizado: decisões da parte, porquês e exemplos com valores reais
- [ ] Fusão em `main` e etiqueta criadas

### 6.3 Documento de decisões

[`docs/DECISOES.md`](DECISOES.md) explica cada decisão em linguagem simples. Serve para estudar e defender o projecto. É um documento vivo, que acompanha todas as partes:

1. **No início da parte, antes do código:** escrever as decisões, o porquê e o que foi rejeitado. Estado 📝.
2. **Durante a parte:** se uma decisão mudar, corrigir o texto no mesmo commit e dizer o que mudou e porquê.
3. **No fim da parte:** trocar exemplos simplificados por valores reais, indicar os ficheiros e passar o estado a ✅.

**Forma de cada decisão:** o que é, porquê, exemplo, pergunta provável com resposta.

**Regras de escrita** (princípios do ASD-STE100 aplicados ao português):

- Uma ideia por frase, com 20 a 25 palavras no máximo.
- Voz activa e verbos simples.
- A mesma palavra para a mesma coisa; termos novos entram no glossário.
- Um exemplo com números sempre que houver uma fórmula.
- Curto, mas completo: se o texto levanta uma pergunta óbvia, responde-lhe logo.

**Prioridade:** o Raio-X da IA é a secção mais cuidada. Cada técnica que passe a escrever no `RegistoDecisao` obriga a actualizá-la.

---

## 7. As partes do projecto

| Parte | Nome | Depende de | Tamanho | Etiqueta |
|:-:|---|:-:|:-:|---|
| 0 | Fundações | – | P | `v0.0-fundacoes` |
| 1 | Núcleo da simulação | 0 | G | `v0.1-nucleo` |
| 2 | Interface mínima jogável | 1 | M | `v0.2-interface` |
| 3 | Pesquisa de caminhos | 1 | M | `v0.3-pesquisa` |
| 4 | Cidadãos autónomos | 3 | M | `v0.4-cidadaos` |
| 5 | CSP: plano urbano | 3 | G | `v0.5-csp` |
| 6 | Lógica: Willfredy | 4 | G | `v0.6-logica` |
| 7 | Rival e modo demonstração | 5, 6 | G | `v0.7-rival` |
| 8 | Classificador e adaptação | 7 | G | `v0.8-aprendizagem` |
| 9 | Q-learning | 7 | M | `v0.9-qlearning` |
| 10 | Níveis, equilíbrio e acabamento | 8 | G | `v0.10-jogo` |
| 11 | Experiências | 9, 10 | M | `v0.11-experiencias` |
| 12 | Auditoria e mundo visual | 11 | G | `v0.12-mundo` |
| 13 | Relatório, defesa e entrega | 12 | M | `v1.0` |

P = pequena, M = média, G = grande. **Na Parte 8 já existem os cinco domínios a funcionar**; daí em diante sobe-se a qualidade.

### Parte 0: fundações

**Objectivo:** ter onde trabalhar com segurança.

**Inclui:** repositório Git, `.gitignore`, `README`, este plano, ambiente virtual com versões fixas, estrutura de pastas, primeiro teste, leitura dos ficheiros de configuração.

**Validação:**
- [x] Num clone novo, os comandos do `README` instalam tudo e o `pytest` passa
- [x] `git status` limpo e nenhum ficheiro do professor no repositório
- [x] `ruff check` sem avisos
- [x] Decisões da [secção 11](#11-decisões-fechadas) registadas

**Commits previstos:** `chore: inicia repositório` · `docs: adiciona plano do projecto` · `chore: define dependências e estrutura` · `test: adiciona primeiro teste`

### Parte 1: núcleo da simulação

**Objectivo:** uma partida completa, sem gráficos, só por código.

**Inclui:** mapa e zonas; catálogo de edifícios lido de `jogo.toml`; estado e `aplicar_accao`; economia, água, energia, poluição e rio; os seis indicadores e o IDS; condições de fim; agente aleatório; ligação à estrada numa versão provisória.

**Validação:**
- [x] 1000 partidas aleatórias terminam sem excepções
- [x] A mesma semente repetida dá exactamente o mesmo estado final
- [x] Os indicadores e o IDS ficam sempre entre 0 e 100
- [x] Os dois exemplos de IDS da secção 3.4 dão 60,8 e 75
- [x] `aplicar_accao` não altera o estado recebido
- [x] Acções ilegais (casa ocupada, sem dinheiro, zona do adversário) são recusadas com o motivo

**Commits previstos:** um por sistema, por exemplo `feat(nucleo): adiciona mapa e zonas` · `feat(nucleo): calcula balanço de água e energia` · `feat(nucleo): calcula IDS`

### Parte 2: interface mínima jogável

**Objectivo:** jogar com o rato contra o agente aleatório, ainda com aspecto simples.

**Inclui:** janela, mapa, menu de construção, painel dos seis indicadores, custo e legalidade ao passar o rato, fim de partida, espaço reservado ao Raio-X.

**Validação:**
- [x] Uma pessoa de fora termina uma partida sem ajuda no controlo
- [x] 30 imagens por segundo ou mais no computador do autor
- [x] Nenhum módulo fora de `interface/` importa Pygame (teste automático)
- [x] Clicar em qualquer sítio, a qualquer momento, não faz o jogo falhar

**Commits previstos:** `feat(interface): desenha mapa` · `feat(interface): adiciona menu de construção` · `feat(interface): mostra indicadores` · `test: impede Pygame fora da interface`

### Parte 3: pesquisa de caminhos

**Objectivo:** BFS, DFS, UCS, Gulosa e A\* correctos, medidos e úteis no jogo.

**Inclui:** função única com estratégia e peso `w`; métricas (nós expandidos, custo, tempo); ligação automática à estrada; visualização dos nós explorados no mapa.

**Matéria:** Cap. II, partes 1 e 2.

**Validação:**
- [x] O exemplo Arad → Bucareste dos slides dá **450** com a Gulosa e **418** com o A\*
- [x] O exemplo UCS dos slides dá S → B → G com custo **10**
- [x] Em 500 mapas aleatórios, A\*, UCS e NetworkX dão sempre o mesmo custo
- [x] Sem caminho possível, devolve "sem solução" e não bloqueia
- [x] Mudar `w` em `ia.toml` altera visivelmente os nós explorados

**Commits previstos:** `feat(pesquisa): adiciona BFS e DFS` · `feat(pesquisa): adiciona UCS` · `feat(pesquisa): adiciona gulosa e A*` · `test(pesquisa): valida exemplo Arad-Bucareste` · `feat(nucleo): liga edifícios à estrada com A*`

### Parte 4: cidadãos autónomos

**Objectivo:** habitantes com necessidades diferentes que afectam o resultado.

**Inclui:** quatro perfis; percepção local; escolha de emprego, escola, clínica e lazer; trajectos com A\*; estado interno com satisfação acumulada; mudar de casa ou sair da cidade; animação no mapa; ficha ao clicar.

**Matéria:** Cap. I, agentes e ambientes.

**Validação:**
- [x] A mesma cidade dá satisfações diferentes a perfis diferentes
- [x] Teste de causa e efeito: retirar a clínica baixa mais a satisfação do idoso do que a do trabalhador
- [x] Cidadão insatisfeito durante 3 turnos muda de casa ou sai
- [x] A ficha mostra a utilidade de cada opção e a escolhida (as 5 melhores; as restantes são contadas)
- [x] Um turno com 50 cidadãos demora menos de 200 ms

**Commits previstos:** `feat(agentes): define perfis de cidadão` · `feat(agentes): calcula utilidade e escolhe destino` · `feat(interface): anima cidadãos` · `test(agentes): verifica efeito da clínica`

### Parte 5: CSP, plano urbano

**Objectivo:** colocar edifícios respeitando restrições, com um resolvedor próprio.

**Inclui:** representação genérica de um CSP; *backtracking*, MRV, *forward checking* e AC-3 com interruptores; conflitos mínimos; restrições da secção 4.4; botão "Onde construir?"; visualização das casas eliminadas e do motivo.

**Matéria:** Cap. III.

**Validação:**
- [x] Resolve o mapa da Austrália com 3 cores e prova que com 2 é impossível
- [x] Encontra solução exactamente quando a força bruta (instâncias pequenas) e o OR-Tools (instâncias reais) encontram
- [x] Todas as soluções passam num verificador independente do resolvedor
- [x] MRV com *forward checking* expande menos nós do que o *backtracking* simples, em média
- [x] Sem solução, informa e indica que restrição relaxar

**Commits previstos:** `feat(csp): adiciona backtracking` · `feat(csp): adiciona MRV e forward checking` · `feat(csp): adiciona AC-3` · `feat(csp): modela plano urbano` · `test(csp): compara com força bruta`

### Parte 6: lógica, o conselheiro Willfredy

**Objectivo:** deduzir problemas da cidade e explicá-los.

**Inclui:** factos, regras e variáveis; unificação; encadeamento para a frente; percepção que transforma números em factos; 20 regras ou mais em ficheiro próprio; árvore "Porquê?"; painel do Willfredy.

**Matéria:** Cap. IV e tutorial de agentes lógicos.

**Validação:**
- [x] Prova `Mortal(Sócrates)` e `Criminoso(West)`, os exemplos das aulas
- [x] Deduz `Urgente(clinica, h)` numa cidade preparada e mostra os 3 passos
- [x] Retirar uma premissa faz desaparecer a conclusão
- [x] O motor termina sempre, mesmo com regras circulares
- [x] Acrescentar uma regra no ficheiro funciona sem mexer no motor

**Commits previstos:** `feat(logica): adiciona unificação` · `feat(logica): adiciona encadeamento para a frente` · `feat(logica): adiciona regras de saúde e ambiente` · `feat(interface): mostra árvore de explicação`

### Parte 7: rival e modo demonstração

**Objectivo:** adversário forte e explicável, e agentes a jogar entre si.

**Inclui:** agentes reactivo, de utilidade e Minimax; cortes alfa-beta; sequência completa da secção 4.1 (sem aprendizagem ainda); `RegistoDecisao` e Raio-X; modo demonstração com escolha dos dois agentes, velocidade, pausa, passo a passo e semente; torneio sem janela.

**Matéria:** Caps. I e II. O Minimax vem referido no enunciado mas não está nos slides disponíveis, por isso exige estudo próprio (Russell e Norvig).

**Validação:**
- [x] Minimax com e sem cortes escolhe jogada com o **mesmo valor** em 200 estados
- [x] No jogo do galo, o mesmo código Minimax nunca perde
- [x] Em 200 partidas (100 sementes, lados trocados), o Minimax vence o Aleatório em 90 % ou mais e o de Utilidade em 60 % ou mais
- [x] A jogada do rival demora menos de 2 segundos
- [x] O Raio-X explica cada jogada e coincide com o que foi jogado
- [x] O exemplo do Raio-X em `DECISOES.md` passa a ser uma jogada real, com a semente indicada
- [x] Uma demonstração completa corre sem intervenção

**Commits previstos:** `feat(agentes): adiciona presidente reactivo` · `feat(pesquisa): adiciona Minimax` · `perf(pesquisa): adiciona cortes alfa-beta` · `feat(interface): adiciona modo demonstração` · `feat(interface): adiciona Raio-X da IA`

### Parte 8: classificador e adaptação

**Objectivo:** o jogo aprende o estilo do jogador e reage.

**Inclui:** agentes de estilo com ruído; geração do conjunto de dados; treino e comparação dos três modelos; modelo guardado com métricas, versão e semente; previsão durante a partida; missões por estilo; desafio `D` com histerese; perfil guardado; recolha de partidas humanas com carta secreta e consentimento, sem dados pessoais.

**Matéria:** Cap. VII e tutorial de redes neuronais.

**Validação:**
- [x] `python scripts/treinar.py` reproduz as métricas guardadas
- [x] Nenhuma partida aparece ao mesmo tempo no treino e no teste (teste automático)
- [ ] F1 macro de 0,80 ou mais no turno 10, com agentes não vistos no treino, e 0,20 ou mais acima da referência. **Não atingido:** cerca de 0,76, com a referência a 0,10. As razões e as cinco tentativas estão em `DECISOES.md`, 13.5
- [x] Se der perto de 100 %, investigar: os agentes podem ser demasiado óbvios (não deu)
- [x] Dois jogadores simulados, um fraco e um forte, recebem desafio e missões diferentes
- [x] Sem o ficheiro do modelo, o jogo continua com um comportamento por defeito

**Commits previstos:** `feat(aprendizagem): gera partidas etiquetadas` · `feat(aprendizagem): treina e compara modelos` · `feat(aprendizagem): prevê estilo na partida` · `feat(aprendizagem): adapta desafio com histerese`

### Parte 9: Q-learning

**Objectivo:** um rival que melhora por experiência própria.

**Inclui:** discretização do estado; tabela Q; treino sem janela com ε decrescente; curva de aprendizagem; agente no modo demonstração; visualização dos valores Q do estado actual.

**Matéria:** mini tutorial dos cinco agentes.

**Validação:**
- [x] O mesmo código aprende a grelha 5 × 5 do professor e chega ao objectivo em 8 passos
- [x] A curva de recompensa média sobe e estabiliza
- [x] Depois do treino, vence a versão sem treino em 70 % ou mais de 200 partidas com sementes novas: 72 % (margem de erro de 65 a 78)
- [ ] O relatório indica a percentagem dos 216 estados que foi visitada. O número já existe, 72 % (`DECISOES.md`, 14.10); o relatório é a Parte 14

**Commits previstos:** `feat(aprendizagem): discretiza estado` · `feat(aprendizagem): adiciona Q-learning` · `test(aprendizagem): valida grelha do tutorial` · `feat(agentes): adiciona presidente Q-learning`

### Parte 10: níveis, equilíbrio e acabamento

**Objectivo:** transformar o sistema num jogo que dá gosto jogar.

**Inclui:** cinco níveis; tutorial no nível 1; nível 5 personalizado, gerado por CSP a partir do perfil; modo cooperativo Salvar o Rio; eventos; calibração por simulação; arte e sons com licença livre e créditos; menus, pausa e guardar partida; contraste adequado e informação nunca dada só pela cor.

**Validação:**
- [x] Cada nível é ganhável, provado por pelo menos um agente: o Minimax passa os cinco (`DECISOES.md`, 15.13)
- [x] A taxa de vitória de um mesmo agente de referência desce do nível 1 ao 5: 92, 79, 46, 42 e 38 %. Do 3 ao 5 as margens de erro tocam-se
- [x] Nenhum edifício aparece em mais de 40 % das construções dos agentes vencedores: a Habitação fica em 30 %
- [x] A vantagem de jogar primeiro fica abaixo de 55 % em 200 partidas entre agentes iguais: 51,6 % no Minimax e 52,4 % no Utilidade, sem contar empates
- [ ] Teste com 5 pessoas ou mais: sabem dizer o que aprenderam e as falhas graves foram corrigidas. O guião está pronto em `TESTE_COM_PESSOAS.md`
- [x] Dois perfis diferentes geram mundos diferentes no nível 5, ambos com solução
- [x] No cooperativo, o parceiro ajuda: a equipa salva o rio mais vezes do que com um parceiro aleatório: 100 % contra 0 %
- [ ] O executável abre e joga uma partida numa conta sem Python. Já joga três partidas fora do projecto e sem Python no caminho; falta outra conta ou outro computador
- [x] Todos os recursos externos constam de `CREDITOS.md`

**Commits previstos:** um por nível, `feat(interface): adiciona tutorial` · `fix(nucleo): equilibra custos de energia` · `docs: adiciona créditos`

### Parte 11: experiências

**Objectivo:** números e gráficos que provem as afirmações do relatório.

**Inclui:** as sete experiências da [secção 8](#8-experiências-para-o-relatório), cada uma com um script que gera tabela e gráfico.

**Validação:**
- [x] Um só comando regenera todas as tabelas e figuras: `python -m scripts.experiencias`. Um teste confirma que as tabelas publicadas vêm das medições
- [x] Cada resultado indica semente, número de repetições e dispersão (`resultados/RESULTADOS.md`)
- [x] Os resultados maus também são relatados e discutidos: "O que não correu bem", em cada experiência (`DECISOES.md`, 16.6 a 16.12)

**Commits previstos:** um por experiência, por exemplo `test(experiencias): compara algoritmos de caminho`

### Parte 12: auditoria e mundo visual

**Objectivo:** rever o jogo contra a grelha e dar-lhe o aspecto, o espaço e a fluidez que faltavam.

**Inclui:** auditoria por critério; vista isométrica com imagens CC0; ecrã inteiro, câmara, aproximação e mapa pequeno; pessoas que andam; efeitos ligados ao estado da cidade; cidade grande no jogo livre; velocidade.

**Validação:**
- [x] As regras, os níveis e os modelos não mudaram: as experiências da Parte 11 continuam a valer
- [x] 60 imagens por segundo em 1920 × 1080, também enquanto o rival pensa
- [x] Clicar em qualquer sítio, com qualquer aproximação, acerta na casa certa
- [x] Todos os recursos externos constam de `CREDITOS.md`, com licença que permite usá-los
- [x] O executável leva as imagens e passa no ensaio, com o rival noutro processo

### Parte 13: jogo vivo

**Objectivo:** corrigir o que as experiências mostraram fraco e dar vida à cidade.

**Inclui:** código dividido; melhorias de edifícios, rendimento da indústria, chuva e neve; desafio face ao rival; classificador com dados novos; rival que pensa na tua vez (medido e recusado); casas que evoluem, dia e noite, mapas de calor; resultados animados; opções, gráfico final, estrelas e dificuldade.

**Validação:**
- [ ] Nenhum edifício abaixo de 2 % das construções dos vencedores, e indústria em pelo menos 25 % das cidades vencedoras. **Não cumprido:** indústria em 20 %, e três edifícios abaixo de 2 % (`DECISOES.md`, 18.3)
- [x] Menos partidas do jogador fraco acabam com o rival na força máxima do que as 14 em 100 medidas: são 10
- [x] O classificador foi testado uma só vez, com sementes nunca usadas
- [x] O Salvar o Rio já não se ganha sempre: a pessoa simulada passa entre 40 e 70 % (62 %)
- [x] Modelos treinados e as sete experiências repetidas com as regras novas
- [x] 60 imagens por segundo com os efeitos todos, e tudo legível com "menos movimento"
- [x] O executável passa no ensaio

### Parte 14: relatório, defesa e entrega

**Objectivo:** entregar e defender sem surpresas.

**Inclui:** relatório em PDF; apresentação; guião de defesa; vídeo narrado; executável final.

**Estrutura do relatório:** introdução e objectivo educativo; regras; modelação dos agentes (PEAS); cada domínio com onde, como e porquê; arquitectura; testes e resultados; limitações; conclusão; ferramentas usadas; referências.

**Validação:**
- [ ] O jogo corre num computador limpo, seguindo só o `README`
- [ ] Todas as decisões em `DECISOES.md` estão no estado ✅ e coincidem com o código
- [ ] Os seis desafios da secção 9 foram ensaiados com cronómetro, duas vezes
- [ ] O autor explica qualquer módulo escolhido ao acaso, com o código à frente
- [x] Todos os requisitos R1 a R16 têm prova indicada no relatório (anexo A)
- [x] Etiqueta `v1.0` criada

---

## 8. Experiências para o relatório

| # | Pergunta | Compara-se | Medidas |
|:-:|---|---|---|
| E1 | Que algoritmo de caminho é melhor? | BFS, DFS, UCS, Gulosa, A\* | Custo, nós, tempo |
| E2 | Que efeito tem `w`? | w = 0; 0,5; 1; 1,5; 2; 5 | Nós e desvio ao óptimo |
| E3 | Quanto poupam os cortes alfa-beta? | Com e sem, profundidades 1 a 3 | Nós, tempo |
| E4 | Que técnica de CSP mais ajuda? | Simples, +MRV, +FC, +AC-3, conflitos mínimos, OR-Tools | Nós, retrocessos, tempo, sucesso |
| E5 | Que modelo classifica melhor? | Árvore, regressão logística, MLP, referência | F1 macro, matriz de confusão, por turno 5, 10 e 15 |
| E6 | Que agente joga melhor? | Torneio entre os cinco agentes | Vitórias com intervalo de confiança, IDS |
| E7 | A adaptação funciona? | Jogador fraco e forte, com e sem adaptação | Desafio, missões, margem no resultado |

**Regras:** mesmas sementes para todos os concorrentes; lados trocados; 200 partidas por par, o que dá uma margem de cerca de ±7 pontos percentuais a 95 %. A curva do Q-learning (Parte 9) acompanha a E6.

---

## 9. Preparação da defesa

| Desafio do enunciado | O que fazemos ao vivo |
|---|---|
| 1. Jogar contra o sistema | Nível 3, com o Raio-X aberto |
| 2. Explicar como o agente escolhe | Seguir a sequência da secção 4.1 numa jogada real |
| 3. Alterar um parâmetro da pesquisa | Mudar `w` de 1 para 5 em `ia.toml` e comparar nós e custo; ou a profundidade do Minimax |
| 4. Demonstrar uma restrição ou regra | Tentar pôr indústria junto a casas; mudar a distância mínima e repetir; abrir o "Porquê?" do Willfredy |
| 5. Mostrar o treino do modelo | Correr `treinar.py`, ver a matriz de confusão e a árvore de decisão |
| 6. Explicar uma decisão do computador | Pausar o modo demonstração e ler o `RegistoDecisao` |

**Perguntas prováveis, a saber responder sem apoio:**

- Porque é que a heurística é admissível? E se o custo mínimo da estrada baixar para 0,5?
- Porque é que os cortes alfa-beta não alteram o resultado?
- Qual a diferença entre *forward checking* e AC-3?
- Porque não usar só regras em vez de aprendizagem?
- Os dados são sintéticos: o que é que isso limita?
- Qual a diferença entre o agente de utilidade e o de aprendizagem?
- O que acontece se γ for 0?

**Plano B:** vídeo gravado, versão numa pen, segundo computador testado e partida guardada a meio.

---

## 10. Riscos e ordem de corte

| Risco | Sinal | Resposta |
|---|---|---|
| Âmbito grande para uma só pessoa | A Parte 5 atrasa muito | Aplicar a ordem de corte abaixo |
| Rival lento | Mais de 2 s por jogada | Reduzir `k`, depois a profundidade |
| Simulação lenta para treinar | Menos de 20 partidas por segundo | Perfilar e simplificar trajectos no treino |
| Uma estratégia ganha sempre | Um edifício domina no torneio | Calibrar em `jogo.toml` |
| Classificador fraco | F1 abaixo de 0,80 | Rever entradas; reduzir a 3 classes |
| Q-learning não converge | Curva plana | Simplificar o estado, rever a recompensa |
| Falha no dia da defesa | – | Plano B da secção 9 |

**Se uma parte estiver a prejudicar a qualidade do todo, simplifica-se por esta ordem:**

1. Som e animações extra
2. Modo cooperativo
3. Gerador do nível 5 (passa a mapa fixo)
4. Níveis 2 e 4 (ficam três)
5. Q-learning
6. AC-3 e conflitos mínimos

**Nunca se corta:** os cinco domínios, os dois modos, o Raio-X, os testes, o relatório.

---

## 11. Decisões fechadas

| Questão | Decisão | Origem |
|---|---|---|
| Domínios | Os cinco | Autor, 30-12-2026 |
| Grelha | "Nova grelha de avaliação", secção 3 do PDF | PDF e infográficos |
| Grupo | Projecto individual | Autor |
| Entrega | Código, executável, relatório, vídeo e apresentação; sem limite de páginas | Autor |
| Uso de ferramentas de IA | Nenhuma regra no PDF, nos infográficos nem na página do Classroom | Verificado a 30-12-2026 |
| Bibliotecas | Algoritmos próprios; bibliotecas sugeridas como apoio e árbitro ([secção 5.1](#51-tecnologias)) | Infográficos |
| Aprovação do tema | EcoCity aprovado pelo docente | Autor |
