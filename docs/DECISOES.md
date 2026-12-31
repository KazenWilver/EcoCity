# EcoCity explicado: decisões e porquês

Este documento serve para estudar e defender o projecto. Cada decisão responde às mesmas perguntas, pela mesma ordem:

- **O que é:** a decisão, numa ou duas frases.
- **Porquê:** a razão, e o que foi rejeitado.
- **Exemplo:** um caso concreto, quando ajuda.
- **Pergunta provável:** o que te podem perguntar, com a resposta.

**Estado de cada tema:** ✅ já está no código · 📝 decidido, ainda por programar.

**É um documento vivo.** Cresce em cada parte do projecto. As decisões entram antes do código e são revistas no fim da parte.

**Números antigos.** A Parte 13 mudou a economia do jogo (secção 18.3). As tabelas "O que medimos" das Partes 1 a 10 mostram o que se mediu em cada altura, com as regras de então. Os números actuais estão nas secções 16 e 18.

**Como está escrito.** Segue os princípios do ASD-STE100, uma norma de escrita técnica simples. Usa frases curtas, uma ideia por frase e voz activa. Usa sempre a mesma palavra para a mesma coisa. A norma oficial é para inglês; aqui aplicamos as ideias ao português.

## Índice

1. [Palavras que tens de saber](#1-palavras-que-tens-de-saber)
2. [O jogo](#2-o-jogo)
3. [O Raio-X da IA](#3-o-raio-x-da-ia)
4. [As técnicas de IA, uma a uma](#4-as-técnicas-de-ia-uma-a-uma)
5. [Parte 0: fundações](#5-parte-0-fundações)
6. [Parte 1: núcleo da simulação](#6-parte-1-núcleo-da-simulação)
7. [Parte 2: interface mínima jogável](#7-parte-2-interface-mínima-jogável)
8. [Parte 3: pesquisa de caminhos](#8-parte-3-pesquisa-de-caminhos)
9. [Parte 4: cidadãos autónomos](#9-parte-4-cidadãos-autónomos)
10. [Parte 5: CSP, plano urbano](#10-parte-5-csp-plano-urbano)
11. [Parte 6: lógica, o conselheiro Willfredy](#11-parte-6-lógica-o-conselheiro-willfredy)
12. [Parte 7: rival e modo demonstração](#12-parte-7-rival-e-modo-demonstração)
13. [Parte 8: classificador e adaptação](#13-parte-8-classificador-e-adaptação)
14. [Parte 9: Q-learning](#14-parte-9-q-learning)
15. [Parte 10: níveis, equilíbrio e acabamento](#15-parte-10-níveis-equilíbrio-e-acabamento)
16. [Parte 11: experiências](#16-parte-11-experiências)
17. [Parte 12: auditoria e mundo visual](#17-parte-12-auditoria-e-mundo-visual)
18. [Parte 13: jogo vivo](#18-parte-13-jogo-vivo)
19. [Resumo para rever antes da defesa](#19-resumo-para-rever-antes-da-defesa)

---

## 1. Palavras que tens de saber

| Palavra | Significado neste projecto |
|---|---|
| **Agente** | Quem percebe a cidade e decide sozinho: um cidadão ou o rival |
| **Rival** | O presidente controlado pelo computador |
| **Estado** | A fotografia completa da partida num momento |
| **Acção** | O que um presidente faz no turno: construir, demolir ou poupar |
| **Turno** | Uma acção de cada presidente; depois a cidade vive |
| **IDS** | A pontuação da cidade, de 0 a 100 |
| **Facto** | Uma verdade sobre a cidade, por exemplo "falta energia" |
| **Regra** | "Se isto e aquilo, então aquilo outro" |
| **Premissa** | O que uma regra exige para se aplicar: a parte do "se" |
| **Conclusão** | O facto novo que uma regra dá: a parte do "então" |
| **Predicado** | O nome de um facto: em `Falta(clinica, h)` é `Falta` |
| **Variável** | Uma letra que serve para qualquer coisa: em `Falta(clinica, h)` é `h` |
| **Unificação** | Descobrir por que valores se trocam as variáveis para dois factos ficarem iguais |
| **Base de conhecimento** | Os factos e as regras que o agente lógico tem |
| **Restrição** | Uma condição que não se pode violar |
| **Heurística** | Uma estimativa rápida de quanto falta |
| **Nó** | Um ponto da pesquisa. No mapa, é uma casa |
| **Fronteira** | Os nós já vistos que esperam a sua vez |
| **Expandir** | Tirar um nó da fronteira e ver os vizinhos |
| **Candidata** | Uma jogada que o rival está a considerar |
| **Modelo** | O que o computador aprendeu com dados |
| **Estilo** | A maneira de jogar: Industrialista, Ecologista, Social ou Equilibrado |
| **F1 macro** | Nota de um classificador, de 0 a 1, com o mesmo peso para cada estilo |
| **Histerese** | Um limite para subir e outro, mais baixo, para descer |
| **Situação** | Uma das 216 maneiras de resumir a cidade, para o Q-learning |
| **Prioridade** | A área em que o Q-learning decide construir |
| **Recompensa** | Os pontos que o Q-learning ganha ou perde num turno |
| **Exploração (ε)** | A probabilidade de experimentar uma prioridade ao acaso durante o treino |
| **Nível** | Uma das partidas do jogo, com regras e objectivo próprios |
| **Objectivo** | A nota mínima que um nível pede, além de vencer |
| **Força** | O esforço do rival: Calmo, Normal ou Forte |
| **Evento** | Algo que atinge as duas cidades: seca, avaria ou festa |
| **Agenda** | Os eventos de uma partida, marcados pela semente |
| **Bem comum** | O valor de uma equipa: a cidade mais fraca e o rio |
| **Mundo** | A cidade começada do nível 5 |
| **Folga** | Quantos pontos o rival aceita perder ao escolher a jogada |
| **Perfil** | O tipo de cidadão: estudante, trabalhador, idoso ou família |
| **Utilidade** | A nota que um cidadão dá a uma opção, de 0 a 100 |
| **Satisfação** | A utilidade com memória dos turnos anteriores |
| **Percepção** | O que um agente vê antes de decidir |
| **Interface** | A janela do jogo: o que se vê e onde se clica |
| **Sessão** | A partida em curso vista pela interface: estado, escolha e mensagem |

---

## 2. O jogo

### 2.1 Um rio para duas cidades ✅

**O que é.** As duas cidades usam o mesmo rio. Se o rio morrer, as duas perdem.

**Porquê.**
- O enunciado pede um adversário, mas sem violência. Aqui compete-se por ter a melhor cidade.
- Ensina o problema do bem comum: poluir ajuda um, mas prejudica todos.
- Obriga a IA a equilibrar dois objectivos: ganhar e não destruir o rio.

**Rejeitado.** Uma cidade só, sem adversário. O Minimax deixava de fazer sentido.

**Pergunta provável.** *"Onde está o valor educativo?"* O jogador descobre que energia, água, casas e ambiente dependem uns dos outros. Não responde a perguntas: aprende com as consequências.

### 2.2 A pontuação castiga o desequilíbrio ✅

**O que é.** O IDS junta seis indicadores: habitação, transportes, água, energia, espaços verdes e qualidade de vida.

```text
IDS = 0,7 × média + 0,3 × o pior indicador
```

**Porquê.** Só com a média, uma cidade sem água ainda podia ganhar. O pior indicador puxa a nota para baixo.

**Exemplo.**

| Cidade | Indicadores | Média | Pior | IDS |
|---|---|:-:|:-:|:-:|
| A, desequilibrada | cinco a 90 e um a 20 | 78,3 | 20 | **60,8** |
| B, equilibrada | seis a 75 | 75 | 75 | **75** |

A cidade A tem melhor média. Mesmo assim, ganha a B.

**Pergunta provável.** *"Porquê 0,7 e 0,3?"* São valores de partida. Dão mais peso ao conjunto, mas uma área abandonada custa caro. Estão em `config/jogo.toml`. As simulações da Parte 10 não mostraram razão para os mudar (secção 15.13).

### 2.3 Uma acção por turno, com a estrada incluída ✅

**O que é.** Em cada turno faz-se uma só acção. Ao construir, o jogo liga o edifício à estrada pelo caminho mais barato.

**Porquê.**
- Com uma acção por turno, a partida fica como no xadrez: joga um, joga o outro. É o formato de que o Minimax precisa.
- A estrada automática poupa trabalho aborrecido ao jogador.
- Torna a pesquisa necessária: sem ela não se constrói nada.

### 2.4 Três modos: jogador, demonstração e cooperativo ✅

| Modo | Quem joga | Porquê existe |
|---|---|---|
| Jogador | Tu contra a IA | Obrigatório no enunciado |
| Demonstração | IA contra IA | Obrigatório; permite observar as decisões |
| Cooperativo | Tu e a IA juntos | Ideia sugerida no infográfico do professor |

**Pergunta provável.** *"O que muda na IA no modo cooperativo?"* Só o objectivo. Contra ti, a IA quer aumentar a diferença entre as cidades. Contigo, quer aumentar a nota da cidade mais fraca e salvar o rio. A técnica de pesquisa é a mesma.

---

## 3. O Raio-X da IA

Esta é a parte mais importante para a defesa.

### 3.1 O que é ✅

O Raio-X é um painel ao lado do mapa. Mostra **como o rival chegou à jogada**, passo a passo.

**Porquê.** O enunciado diz que não basta pôr o nome "IA" num botão. É preciso mostrar **onde, como e porquê** cada técnica é usada. O Raio-X mostra-o durante o jogo, ao vivo.

### 3.2 A ideia em seis perguntas

Escolher uma jogada é responder a seis perguntas, por esta ordem. Cada técnica responde a uma.

| # | Pergunta | Quem responde | Exemplo de resposta |
|:-:|---|---|---|
| 1 | O que está mal? | Lógica | Falta energia e há muita poluição |
| 2 | Que área devo priorizar? | Q-learning | Energia |
| 3 | Onde posso construir? | CSP | O parque solar cabe na casa 2 |
| 4 | O que costuma fazer o adversário? | Classificador | É provavelmente Industrialista |
| 5 | Que jogada resiste à melhor resposta dele? | Minimax | Parque solar |
| 6 | Por onde passa a estrada? | A\* | Pela direita, 2 casas |

**A pergunta 2 e a pergunta 5 são de rivais diferentes.** O rival Q-learning responde à 2 com a sua tabela e não compara jogadas. O rival Minimax compara todas as áreas na 5, por isso não precisa da 2. A pergunta 4 só se faz quando o adversário é uma pessoa.

**Porquê esta ordem.** Cada passo reduz o trabalho do seguinte. A lógica escolhe os tipos de edifício. O CSP elimina os sítios proibidos. Assim, o Minimax só compara poucas jogadas, todas válidas.

**Porquê várias técnicas e não uma só.** Cada uma tem uma fraqueza que outra cobre:

| Se só houvesse… | Problema |
|---|---|
| Lógica | Sabe o que falta, mas não compara jogadas |
| CSP | Sabe o que é permitido, mas não o que é melhor |
| Minimax | Teria milhões de jogadas para comparar |
| Aprendizagem | Decidia, mas era difícil explicar porquê |

### 3.3 Uma jogada completa

Esta jogada é **real**. Para a ver no jogo: **Ver demonstração**, cidade 1 Minimax, cidade 2 Utilidade, **semente 7**. Vê até ao turno 7 e recua com a seta esquerda até à decisão da cidade 1.

Situação: turno 7. A cidade 1 tem 356 moedas. Produz 10 de energia e gasta 14.

**Passo 1. A lógica encontra o problema.**

```text
Factos:    Defice(energia, d1)             porque 10 < 14
           PodePagar(parque_solar, d1)     porque custa 160 e há 356
Regra R9:  Defice(energia, d) ∧ PodePagar(parque_solar, d) → Recomenda(parque_solar, d)
Conclusão: Recomenda(parque_solar, d1)
```

A regra fala de uma cidade qualquer, `d`. O motor descobre que `d = d1` serve. Isso chama-se **unificação**.

A lógica também recomenda uma clínica, para duas habitações.

**Passo 2. O CSP procura sítios válidos.** Põe os dois edifícios num só plano, sem violar regras:

- Parque solar em (5, 7).
- Clínica em (3, 10).

Precisou de 2 tentativas e nunca voltou atrás.

**Passo 3. O Minimax compara jogadas.** Para cada candidata, imagina a **melhor resposta do adversário**. O valor é a vantagem da cidade 1 depois dessa resposta.

| Candidata | Se ele fizer um parque solar | Uma clínica | Uma habitação | Pior caso |
|---|:-:|:-:|:-:|:-:|
| Parque solar (3, 10) | 16,6 | 17,6 | 13,3 | **13,3** |
| Parque solar (5, 7) | 16,3 | 17,3 | 13,0 | **13,0** |
| Poupar | 11,2 | 12,2 | 8,0 | **8,0** |

O pior caso é sempre a habitação, por isso é a que o painel mostra nas duas primeiras. A cidade 1 escolhe o melhor dos piores casos: **parque solar em (3, 10), 13,3**.

*O plano do CSP dizia (5, 7).* O CSP garante que as duas casas são permitidas. Só o Minimax sabe qual rende mais. Por isso o painel diz "Outra casa teve melhor valor do que a do plano".

*Corte alfa-beta.* Em Poupar, o painel mostra "até 11,2" e não 8,0. A primeira resposta já dava 11,2, menos do que 13,3. Poupar já não podia ganhar, e as outras respostas ficaram por ver.

*Porquê 2 jogadas à frente e não 3.* O Minimax tentou a terceira, mas chegou ao limite de 250 estados a meio. Nesse caso usa a última volta que acabou.

**Passo 4. O A\* liga a estrada.** A casa (3, 10) já toca numa rua. Não é preciso construir mais. A jogada custa **160** moedas.

**Um exemplo com retrocesso, feito à mão.** Nesta jogada o CSP acertou à primeira. Para perceber como ele desiste, usa estes números pequenos. O rival quer colocar indústria (I), habitação (H) e parque solar (S). Há quatro casas livres em fila: 1, 2, 3 e 5. I e H ficam a 3 casas ou mais uma da outra.

1. Tenta I na casa 3. Para H sobram 1, 2 e 5, todas demasiado perto. **H fica sem opções, por isso desiste já desta casa.**
2. Tenta I na casa 1. Para H só serve a 5.
3. Põe H na 5. Para S sobram 2 e 3. Escolhe a 2.

Resultado: I = 1, H = 5, S = 2, em 4 tentativas. Sem o *forward checking* eram 12.

### 3.4 O que o painel mostra

A mesma jogada, como aparece no jogo:

```text
┌─ Raio-X da IA: Minimax ─────────────────────────────┐
│ ◄ ► Turno 7, cidade 1: Parque solar (3, 10)         │
│ Problema   Falta energia (produz 10, gasta 14)      │
│            Regra R9: convém               [Porquê?] │
│ Sítios     CSP: 2 edifícios num só plano, 2 nós,    │
│            0 retrocessos                            │
│            Outra casa teve melhor valor do que a    │
│            do plano.                                │
│ Comparação                 Valor  Resposta esperada │
│ Parque solar (3, 10)        13,3  Habitação (14, 8) │
│ Parque solar (5, 7)      até 13,0  Habitação (14, 8) │
│ Poupar                   até 11,2  Parque solar (15,6)│
│ Paragem (3, 10)          até 10,5  Parque solar (15,6)│
│ 2 jogadas à frente, 250 nós, 304 ramos cortados     │
│ Estrada    A*: 10 nós. Já havia rua à porta.        │
└─────────────────────────────────────────────────────┘
```

- **◄ ►** mostram as decisões anteriores. O mapa volta a ser o que o agente viu, com o plano do CSP numerado.
- **Porquê?** abre a árvore da lógica, até aos números da cidade.
- **O rato numa candidata** mostra a casa no mapa.

**Como ler na defesa.** Lê de cima para baixo e junta as linhas com "por isso":

> "Falta energia, **por isso** a regra R9 recomenda um parque solar. O CSP encontrou sítios válidos para ele e para a clínica que vem a seguir. O Minimax comparou oito jogadas e o parque solar em (3, 10) é o que resiste melhor à resposta do adversário, **por isso** foi o escolhido."

### 3.5 Como é feito ✅

**O que é.** Cada decisão cria uma ficha chamada `RegistoDecisao`. Cada técnica escreve nela o que fez, **no momento em que o faz**. O painel só lê a ficha.

```text
Lógica ──┐
CSP ─────┤
Minimax ─┼──► RegistoDecisao ──► Painel Raio-X
A* ──────┤                  └──► Ficheiro para o relatório
Modelos ─┘
```

**Porquê assim.**
- **É verdadeiro.** A explicação sai do próprio cálculo. Não é um texto escrito depois para parecer bem.
- **É testável.** Um teste confirma que a jogada da ficha é a jogada feita no mapa.
- **É separado.** A IA não sabe que o painel existe, por isso também funciona sem janela.

**Rejeitado.**

| Alternativa | Porque não |
|---|---|
| Mensagens soltas na consola | Difíceis de ler e de testar |
| Explicações escritas à mão | Podiam não corresponder à decisão real |
| Pedir a explicação a um modelo de linguagem | Podia inventar; e não é matéria da disciplina |

**Pergunta provável.** *"Como sei que o painel não está a inventar?"* Muda um parâmetro em `config/ia.toml`, como a profundidade do Minimax. Os números do painel mudam, porque vêm do cálculo.

**Pergunta provável.** *"E se a IA jogar mal?"* O Raio-X mostra isso também. Vê-se em que passo falhou: um facto em falta, uma restrição apertada ou pouca profundidade.

---

## 4. As técnicas de IA, uma a uma

### 4.1 Agentes: cidadãos com vontades diferentes ✅

**O que é.** Cada cidadão dá uma nota à sua vida. A nota depende do perfil: estudante, trabalhador, idoso ou família.

**Porquê utilidade e não regras simples.** Um cidadão tem desejos em conflito: um destino importante *ou* um destino perto. A utilidade transforma tudo num número e permite comparar.

**Exemplo.** O mesmo bairro, com e sem clínica. Os valores são do jogo e um teste confirma a diferença:

| Perfil | Peso dos serviços | Com clínica | Sem clínica | Perda |
|---|:-:|:-:|:-:|:-:|
| Idoso | 0,40 | 97,5 | 81,3 | **−16,2** |
| Estudante | 0,35 | 92,5 | 80,8 | **−11,7** |
| Família | 0,25 | 98,8 | 90,4 | **−8,3** |
| Trabalhador | 0,10 | 97,5 | 94,2 | **−3,3** |

Conta do idoso: os serviços descem de 100 para 67, e perde `0,40 × 33,3 = 13,3`. Passa a ir ao parque, e a nota do trajecto desce de 83 para 64: perde mais `0,15 × 19 = 2,9`.

**Pergunta provável.** *"Que tipo de agente é?"* Baseado em utilidade, com memória. Guarda a satisfação dos turnos anteriores. Se estiver mal durante 3 turnos, muda de habitação ou sai. Os pormenores estão na [secção 9](#9-parte-4-cidadãos-autónomos).

### 4.2 Pesquisa de caminhos: A\* ✅

**O que é.** O A\* procura o caminho mais barato. Escolhe sempre o ponto com menor `f`:

```text
f = g + w × h
g = o que já gastei     h = o que estimo que falta     w = confiança na estimativa
```

**Porquê A\*.** Dá o caminho óptimo, como o UCS, mas visita normalmente menos pontos, porque a estimativa o orienta.

**Exemplo.** Dois pontos por explorar. A tem g = 4 e h = 3. B tem g = 2 e h = 6.

| `w` | f de A | f de B | Explora primeiro | Comporta-se como |
|:-:|:-:|:-:|:-:|---|
| 0 | 4 | 2 | B | UCS: ignora a estimativa |
| 1 | 7 | 8 | A | A\* |
| 5 | 19 | 32 | A | Quase Gulosa: rápida, mas pode errar |

Este `w` é o parâmetro a mudar ao vivo na defesa. A [secção 8.7](#87-o-que-medimos-nesta-parte-) mostra o efeito em estradas reais do jogo.

**Pergunta provável.** *"Porque é que o resultado é óptimo?"* Porque a estimativa nunca exagera (é admissível) e nunca desce mais do que o custo do passo (é consistente). Usamos a distância em casas vezes o custo mínimo de um passo. O custo real é sempre igual ou maior.

### 4.3 Decisão com adversário: Minimax ✅

**O que é.** O rival imagina a sua jogada, a tua melhor resposta e escolhe o melhor dos piores casos. O exemplo está na [secção 3.3](#33-uma-jogada-completa), passo 3. Os pormenores estão na [secção 12](#12-parte-7-rival-e-modo-demonstração).

**Porquê.** Há dois jogadores com objectivos opostos. Escolher só a jogada mais vistosa ignora a tua resposta.

**Duas simplificações, a assumir na defesa:**
- Só compara as 8 melhores candidatas. Com 3 níveis são no máximo 8 × 8 × 8 = 512 finais.
- Durante o cálculo ignora eventos ao acaso e estima os trajectos. Fica muito mais rápido e um pouco menos exacto.

**Pergunta provável.** *"O corte alfa-beta muda a decisão?"* Não. Só salta ramos que já não podem ganhar. Comparámos os dois em 200 cidades e o valor foi sempre o mesmo. Com cortes, e a 3 jogadas, visita menos 59 % dos estados (secção 16.8).

### 4.4 CSP: onde construir ✅

**O que é.** Três ingredientes:

| Ingrediente | No EcoCity |
|---|---|
| Variáveis | Os próximos 4 edifícios |
| Domínios | As casas livres |
| Restrições | Indústria longe de casas, ETA perto do rio, dinheiro suficiente… |

**Porquê.** Testar tudo é impossível: 4 edifícios em 96 casas dão quase **85 milhões** de combinações.

**As três ajudas:**
- **MRV:** trata primeiro o edifício com menos opções. Se vai falhar, falha cedo.
- ***Forward checking*:** ao colocar um edifício, risca logo os sítios que ficaram proibidos para os outros.
- **AC-3:** compara os edifícios que faltam entre si e risca ainda mais.

**Porquê código próprio e não OR-Tools.** O CSP vale 3 valores e tens de o explicar. O OR-Tools fica como árbitro: resolve o mesmo problema nos testes e confirma a nossa resposta.

Os pormenores e as medições estão na [secção 10](#10-parte-5-csp-plano-urbano).

### 4.5 Lógica: o conselheiro Willfredy ✅

**O que é.** Um conjunto de factos e regras. O motor aplica as regras até não haver nada de novo. Chama-se **encadeamento para a frente**.

**Porquê.** Um número diz *quanto*. A lógica diz *porquê*, em frases que se entendem.

**Exemplo.** Ao carregar em "Porquê?", lê-se de cima para baixo, juntando as linhas com "porque":

```text
É urgente construir uma clínica para a habitação            (R3)
 ├─ porque há risco de saúde na habitação                   (R2)
 │   ├─ porque o ar da habitação é poluído                  (R1)
 │   │   └─ porque uma indústria a 2 casas emite 6 por turno
 │   └─ e não há um parque a 3 casas ou menos
 └─ e não há uma clínica a 6 casas ou menos
```

**Pergunta provável.** *"Porque não usar simples `if`?"* Com `if`, o conhecimento fica preso no código. Aqui as regras estão num ficheiro à parte: acrescenta-se uma sem mexer no motor. E o motor guarda o caminho, por isso sabe explicar-se.

Os pormenores e as medições estão na [secção 11](#11-parte-6-lógica-o-conselheiro-willfredy).

### 4.6 Aprendizagem 1: reconhecer o estilo do jogador ✅

**O que é.** Um classificador observa as tuas jogadas e diz qual é o teu estilo: Industrialista, Ecologista, Social ou Equilibrado.

**Porquê aprender e não escrever regras.** O estilo não se vê directamente. É uma mistura de muitos sinais, e os limites entre estilos não são óbvios.

**De onde vêm os dados.** De 4128 partidas de agentes com estilo conhecido. **Limitação:** são todas simuladas. O jogo já sabe recolher partidas de pessoas, e esses resultados aparecem à parte.

**Porquê comparar três modelos.** A árvore de decisão é fácil de explicar. A regressão logística é uma referência simples. O MLP é a rede neuronal do Cap. VII. Fica o que acertar mais na validação; em caso de empate, o mais simples. Ficou a regressão logística.

**O cuidado principal.** Uma partida inteira vai para o treino **ou** para o teste. Se fosse dividida, o modelo reconhecia a partida em vez de aprender o estilo.

**Para que serve no jogo.** Ajuda o Minimax a prever as tuas jogadas. E dá-te missões na área que mais descuras.

Os pormenores e as medições estão na [secção 13](#13-parte-8-classificador-e-adaptação).

### 4.7 Aprendizagem 2: o rival que treina sozinho (Q-learning) ✅

**O que é.** Uma tabela com uma nota para cada par "situação e prioridade". O rival joga muitas partidas e corrige as notas.

```text
nova nota = nota + α × (recompensa + γ × melhor nota seguinte − nota)
```

**Exemplo.** Nota 2, recompensa 3, melhor nota seguinte 10, α = 0,2 e γ = 0,95:
`2 + 0,2 × (3 + 9,5 − 2) = 4,1`. A nota sobe, porque a escolha correu melhor do que se esperava.

**Porquê uma tabela e não uma rede.** Resumimos a cidade em 216 situações, com 7 prioridades. São 1512 notas: cabem numa tabela que se pode abrir e ler.

**Quem escolhe entre quê.** A lógica diz em que áreas falta algo. A tabela diz qual vem primeiro.

**Resultado.** O treino leva-o de 28 % para 61 % de vitórias contra o Reactivo (secção 14.10).

**Pergunta provável.** *"O que acontece se γ for 0?"* O rival só pensa no lucro imediato. Medimos, ainda com a economia antiga: contra o Reactivo vence 74 %, em vez de 87 % com γ = 0,95.

Os pormenores e as medições estão na [secção 14](#14-parte-9-q-learning).

### 4.8 Adaptação: o desafio ajusta-se ✅

**O que é.** Se a tua cidade está acima do normal, o rival pensa mais fundo. Se está abaixo, abranda e aceita jogadas menos boas.

**Porquê com histerese.** Usa um limite para subir e outro, mais baixo, para descer. Assim a dificuldade não anda sempre a saltar. É a ideia da ventoinha do tutorial: liga a 30 °C e só desliga abaixo de 27 °C.

**Atenção na defesa.** Isto é uma **regra**, não aprendizagem. A aprendizagem está nas secções 4.6 e 4.7.

---

## 5. Parte 0: fundações

### 5.1 Os números ficam fora do código ✅

**O que é.** As regras do jogo estão em `config/jogo.toml` e os parâmetros da IA em `config/ia.toml`.

**Porquê.** O professor pode pedir para alterar um parâmetro ao vivo. Basta mudar uma linha:

```toml
peso_heuristica = 1.0     # passa a 5.0 e o A* comporta-se de outra forma
```

**Porquê TOML e não JSON.** O TOML aceita comentários, e o Python 3.12 já o lê sem instalar nada.

**Onde está.** `ecocity/configuracao.py`. Se o ficheiro faltar ou tiver um erro, a mensagem diz qual é o ficheiro e o problema.

### 5.2 A IA não conhece os gráficos ✅

**O que é.** Só a pasta `ecocity/interface/` pode usar o Pygame.

**Porquê.** Treinar exige milhares de partidas. Sem janela correm muito mais depressa. E os testes não precisam de abrir o jogo.

**Como garantimos.** `testes/test_arquitectura.py` lê todos os ficheiros e falha se alguém importar o Pygame no sítio errado.

### 5.3 A tabela de edifícios foi testada antes ✅

**O que é.** Antes de fixar os preços, simulámos 4000 partidas simples.

**Porquê.** Se fosse impossível construir uma cidade completa, o jogo nascia estragado.

**Resultado.** Com 600 moedas, uma boa ordem de construção completa os 20 edifícios. Ao acaso, a média fica em 6,5. É possível, mas exige pensar.

**O que mudou na Parte 13.** Começa-se agora com 350 moedas. Com 600, a meio da partida o dinheiro já não obrigava a escolher.

**Onde está.** `testes/test_configuracao.py` confirma que a cidade de referência continua viável: energia +5 e água +6. Se alguém mudar um valor e a estragar, o teste avisa.

### 5.4 Versões fixas e ambiente próprio ✅

**O que é.** Cada biblioteca principal tem a versão exacta escrita. O projecto usa um ambiente virtual só seu.

**Porquê.** O jogo tem de funcionar no computador da defesa tal como neste. Confirmámos com uma instalação do zero.

**Porquê duas listas.** `requirements.txt` tem o necessário para jogar. `requirements-dev.txt` junta testes, gráficos e árbitros. Assim o executável fica mais leve.

### 5.5 Um ramo por parte ✅

**O que é.** Cada parte é feita num ramo do Git. Só entra no `main` depois de validada, e recebe uma etiqueta, como `v0.0-fundacoes`.

**Porquê.** O `main` funciona sempre. Se algo correr mal, volta-se à última etiqueta. O histórico mostra a evolução do trabalho.

---

## 6. Parte 1: núcleo da simulação

O núcleo é o jogo sem gráficos. Todos os números desta secção estão em `config/jogo.toml`. Os exemplos são confirmados pelos testes.

**Atenção à palavra "casa".** Aqui, uma casa é um quadrado do mapa, como no xadrez. Onde vivem pessoas chama-se **habitação**.

| Ficheiro em `ecocity/nucleo/` | O que faz |
|---|---|
| `mapa.py`, `regras.py` | Zonas do mapa e catálogo de edifícios |
| `estado.py` | A fotografia da partida |
| `accoes.py` | Construir, demolir, poupar e motivos de recusa |
| `estradas.py` | Liga cada edifício à rua |
| `balanco.py`, `ambiente.py` | Dinheiro, água e energia; ar e rio |
| `indicadores.py` | Os seis indicadores e o IDS |
| `simulacao.py`, `partida.py` | Fecho do turno, fim da partida e jogo completo |

Para ver uma partida na consola: `python -m scripts.simular --semente 7`.

### 6.1 O estado nunca é alterado ✅

**O que é.** `aplicar_accao(estado, accao)` devolve um estado **novo**. O antigo fica igual.

**Porquê.** O Minimax vai experimentar milhares de jogadas em imaginação. Se cada uma mexesse na partida real, era preciso desfazê-las sem falhas.

**Rejeitado.** Alterar o estado e ter uma função "desfazer". É mais rápido, mas um erro pequeno estraga a partida sem se notar.

**Pergunta provável.** *"Copiar tudo não é lento?"* Só se copia o que muda. As regras e os edifícios são partilhados entre estados.

### 6.2 A ponte e a avenida já existem ✅

**O que é.** A partida começa com uma rua na linha 6: a ponte, as duas margens e 3 casas para dentro de cada distrito. As casas contam-se a partir de 0.

**Porquê.** Cada edifício tem de se ligar a uma estrada. Sem uma rua inicial, o primeiro não teria onde se ligar. O mapa é um espelho: nenhum lado começa melhor.

### 6.3 Cada edifício liga-se à estrada ✅

**O que é.** Ao construir, o jogo faz as casas de estrada que faltam. Na Parte 1 procurava a rua mais próxima com BFS. A Parte 3 trocou-o pelo A\*, que procura o caminho até à ponte ([secção 8.4](#84-a-estrada-procura-se-até-à-ponte-)).

**Porquê começar pelo BFS.** Na Parte 1 todas as casas novas custavam o mesmo. Nesse caso o BFS já é óptimo.

**Exemplo.** Um edifício a 3 casas da rua precisa de 2 casas de estrada: 2 × 5 = 10 moedas.

**Regra.** A estrada nova só passa pelo distrito do próprio e pelas margens. Se não houver caminho, a construção é recusada.

### 6.4 Os moradores chegam aos poucos ✅

**O que é.** A procura de habitação cresce todos os turnos:

```text
procura = 4 + 1,3 × turno    chegadas = o menor entre lugares livres e procura por satisfazer
```

**Porquê.** Sem procura, bastava encher o distrito de casas no início. Assim, construir cedo demais deixa habitações vazias. No turno 20 a procura é 30: enche a cidade de referência, que tem 24 lugares, e deixa espaço para um ou dois Prédios.

**Exemplo.** No turno 4 a procura é 9. Com 3 habitações há 12 lugares, mas só 9 moradores.

**O que mudou na Parte 13.** A procura crescia 1 por turno. Com as melhorias cabe mais gente no mesmo sítio, e passou a 1,3.

### 6.5 A economia de um turno ✅

```text
saldo += 2 × moradores + 4 × empregados + rendimento − manutenção
```

**Exemplo.** Turno 4, com 2 habitações e 1 comércio: 8 moradores e 4 empregos.
`2×8 + 4×4 + 0 − (1+1+2) = 28` moedas. Com uma indústria no lugar do comércio, somam-se 70 de rendimento.

**O que mudou.** Na Parte 4 o imposto por empregado subiu de 6 para 10, porque só metade dos moradores trabalha. Na Parte 13 os dois impostos desceram e apareceu o rendimento (secção 18.3).

**Demolir** é grátis, mas gasta o turno e não devolve dinheiro. Se custasse, quem estivesse em dívida não podia livrar-se de um edifício caro. Se devolvesse, construir e demolir seria um truque.

### 6.6 O ar depende da distância ✅

**O que é.** Um edifício poluente afecta as habitações próximas. O efeito desce em linha recta e acaba a 4 casas. Os parques e a reciclagem fazem o contrário.

```text
poluição na casa = soma de emissão × (1 − distância / 4)
qualidade do ar  = 100 − 12 × poluição na casa      (entre 0 e 100)
```

**Exemplo.** Uma central (8) a 2 casas: `8 × 0,5 = 4`, logo o ar fica em `100 − 48 = 52`. Com um parque (−4) a 1 casa: `4 − 3 = 1`, e o ar sobe para 88.

**Porquê.** Ensina a separar indústria e habitação. A poluição não pára na fronteira: também atravessa o rio.

**Rejeitado.** Simular o fumo a espalhar-se de casa em casa. É mais lento e não se consegue confirmar à mão.

### 6.7 O rio tem memória ✅

**O que é.** O ar muda logo quando se demole uma fábrica. O rio não: guarda o dano de todos os turnos.

```text
saúde += 1 + mangais nas margens − 0,2 × poluição total das duas cidades
```

**Exemplo.** Cada cidade tem uma indústria e uma central: poluição 14 + 14 = 28. O rio perde `0,2×28 − 1 = 4,6` por turno. Com dois mangais nas margens, a poluição desce para 20 e o rio perde só `4 − 3 = 1`.

**Efeito na água.** Abaixo de 50 de saúde, as ETA produzem menos. Com saúde 25, uma ETA dá 7 em vez de 14.

**Pergunta provável.** *"Porque é que somam as duas cidades?"* É o problema do bem comum. Quem polui ganha sozinho, mas o dano é dos dois.

### 6.8 Como se mede cada indicador ✅

| Indicador | Conta |
|---|---|
| Habitação | lugares ÷ procura |
| Transportes | média da nota do trajecto de todos os que vieram ([secção 9.2](#92-a-utilidade-junta-cinco-desejos-)); quem fica em casa ou saiu vale 0 |
| Água | oferta ÷ procura |
| Energia | oferta ÷ procura, vezes `0,8 + 0,2 × fracção renovável` |
| Espaços verdes | 60 % ar + 40 % habitações com um parque a 3 casas ou menos |
| Qualidade de vida | utilidade média de todos os que vieram; quem saiu vale 0 |

Todos ficam entre 0 e 100.

**Cidade vazia vale 0.** Sem moradores não falta água nem luz a ninguém. Sem esta regra, não fazer nada podia dar um IDS de 58: cinco notas a 100 e a habitação a 0.

**Exemplo da energia.** A cidade de referência tem energia a mais: 16 da central e 20 solares. A fracção renovável é 20/36 = 0,56. A nota é `100 × (0,8 + 0,2 × 0,56) = 91`.

### 6.9 O que é provisório ✅

| Na Parte 1 | Depois | Parte |
|---|---|:-:|
| Estrada por BFS | A\* com custos (já feito) | 3 |
| Trajecto em linha, sem seguir ruas | Trajecto real pelas estradas (já feito) | 4 |
| Um cidadão médio (média dos 4 perfis) | Cidadãos individuais (já feito) | 4 |
| Sem eventos ao acaso | Seca, avaria, festa | 10 |

**Porquê.** O jogo já corre do início ao fim. Cada peça troca-se depois sem mexer nas outras.

### 6.10 Quando acaba a partida ✅

Verifica-se depois de as duas cidades jogarem, por esta ordem:

1. **Rio a zero:** perdem os dois.
2. **Três turnos seguidos com saldo negativo:** perde quem faliu. Se falirem os dois, ninguém ganha.
3. **Fim do turno 20:** ganha o maior IDS. Se forem iguais com uma casa decimal, é empate.

**Porquê esta ordem.** Se o rio morre, não interessa quem tinha mais dinheiro.

### 6.11 A mesma semente dá a mesma partida ✅

**O que é.** O núcleo não usa acaso. Só o agente aleatório sorteia, e recebe uma semente.

**Exemplo.** A semente 7 acaba sempre no turno 8: a cidade 2 vai à falência e ganha a cidade 1.

**Porquê.** Um erro ou uma jogada curiosa podem repetir-se. E as experiências do relatório são reproduzíveis.

### 6.12 Proibido é diferente de má ideia ✅

**O que é.** O jogo só recusa o impossível: casa ocupada, rio, distrito do adversário, falta de dinheiro ou de caminho. Diz sempre o motivo.

**Porquê.** Pôr uma indústria ao lado de uma habitação é permitido, mas o ar piora e a nota desce. O jogador aprende com a consequência. As distâncias recomendadas entram no CSP, na Parte 5.

### 6.13 O que medimos no fim da parte ✅

Medido de novo na Parte 4, já com os cidadãos:

| Medida | Resultado |
|---|---|
| Cidade de referência, por uma boa ordem | 20 edifícios em 20 turnos, IDS 92,8 |
| 1000 partidas aleatórias | todas acabam sem erros |
| Como acabam | 840 por falência, 159 no fim dos turnos, 1 com o rio morto |
| Quem ganha | cidade 1: 475; cidade 2: 462; ninguém: 63 |

**O que mostra.** É possível ganhar bem, mas jogar ao acaso leva quase sempre à falência. As vitórias repartem-se quase por igual. A diferença de 13 cabe no acaso, por isso nenhum lado tem vantagem visível.

**O que ficou por calibrar.** Quem jogava bem acabava com cerca de 740 moedas por gastar. A Parte 13 resolveu parte disto (secção 18.3).

---

## 7. Parte 2: interface mínima jogável

A interface é a janela do jogo. Mostra o estado e transforma cliques em acções. **Não tem regras do jogo:** essas ficam todas no núcleo.

| Ficheiro em `ecocity/interface/` | O que faz |
|---|---|
| `sessao.py` | Sabe de quem é a vez, o edifício escolhido e o que dizer ao jogador. Não usa Pygame |
| `disposicao.py`, `tema.py` | Onde fica cada zona da janela; cores e letras |
| `mapa.py`, `menu.py`, `paineis.py`, `janelas.py` | Desenham cada zona |
| `app.py` | Abre a janela, lê o rato e o teclado, desenha |

Para jogar: `python -m ecocity`.

### 7.1 A sessão separa a decisão do desenho ✅

**O que é.** A `Sessao` recebe pedidos simples: escolher um edifício, clicar numa casa, passar o tempo. Guarda o estado actual e a mensagem a mostrar. O desenho só lê a sessão.

**Porquê.** O comportamento testa-se sem abrir uma janela. O rato, o teclado e, mais tarde, o tutorial usam as mesmas funções.

**Rejeitado.** Tratar o clique dentro do código que desenha. É mais curto, mas só se testa a olhar para o ecrã.

**Exemplo.** O jogador clica numa casa do rival. A sessão tenta a acção, o núcleo recusa com `AccaoIlegal`, e a sessão mostra o motivo. O estado não muda.

### 7.2 A interface pergunta ao núcleo o que é legal ✅

**O que é.** Ao escolher um edifício, as casas onde ele pode ficar ganham destaque e as outras escurecem. Com o rato por cima vê-se a estrada nova e o custo total, ou o motivo da recusa.

**Porquê.** O destaque vem de `accoes_legais` e o custo vem de `planear_obra`. São as funções que a própria jogada usa. O que se vê é sempre o que acontece.

**Rejeitado.** Repetir as regras na interface. Quando uma regra mudasse, o ecrã e o jogo podiam discordar.

**Exemplo.** Uma habitação a 3 casas da rua mostra `60 + 10 de estrada = 70 moedas`.

### 7.3 O rival espera um pouco antes de jogar ✅

**O que é.** O rival joga 0,7 segundos depois do jogador. A casa onde construiu fica marcada até à jogada seguinte. O tempo está em `config/interface.toml`.

**Porquê.** O computador decide em milésimos de segundo. Sem espera, duas coisas mudavam ao mesmo tempo e ninguém percebia a jogada do rival.

**Durante a espera** os cliques no mapa não fazem nada, por isso um duplo clique não gasta dois turnos.

### 7.4 Depois de cada jogada, a escolha é limpa ✅

**O que é.** Construído um edifício, é preciso escolher outro no menu. O botão direito e a tecla Esc também limpam a escolha.

**Porquê.** São só 20 acções numa partida. Um clique a mais por engano sai caro, sobretudo a demolir.

### 7.5 Tamanho fixo por dentro, janela de qualquer tamanho por fora ✅

**O que é.** O jogo desenha sempre em 1280 × 720. O Pygame estica a imagem até ao tamanho da janela e converte a posição do rato.

**Porquê.** Cada zona tem uma posição fixa e simples. O jogo cabe num portátil e num projector.

**Rejeitado.** Recalcular tudo para cada tamanho. É trabalho sem ganho para um jogo com um mapa fixo.

**Mudou na Parte 12.** O mapa deixou de ser fixo, por isso o ganho passou a existir. Ver [17.4](#174-ecrã-inteiro-e-câmara-).

### 7.6 As cores não são a única pista ✅

**O que é.** O jogador é azul e o rival é laranja. Cada edifício tem um desenho próprio. Todos os indicadores mostram também o número.

**Porquê.** Cerca de 1 em cada 12 homens distingue mal o vermelho do verde. Azul e laranja distinguem-se bem.

### 7.7 O lugar do Raio-X já está reservado ✅

**O que é.** O painel tem o seu espaço à direita, com o tamanho pedido pela [secção 3.4](#34-o-que-o-painel-mostra). Nesta parte só mostrava as últimas jogadas. Desde a Parte 7 mostra a decisão completa.

**Porquê.** Na Parte 7 basta preencher o painel, sem mudar a janela. E o jogo não finge ter uma IA que ainda não existe.

### 7.8 O que medimos nesta parte ✅

| Medida | Resultado |
|---|---|
| Imagens por segundo no computador do autor | cerca de 250, sem limite; o jogo usa no máximo 60 |
| Cliques, movimentos e teclas ao acaso | 16 000, durante várias partidas, sem nenhum erro |
| Módulos fora de `interface/` que importam Pygame | nenhum |

**Como se testa sem janela.** Os testes criam eventos falsos do rato e desenham numa imagem em memória. Estão em `testes/test_sessao.py` e `testes/test_interface.py`.

**Teste com uma pessoa de fora.** Terminou uma partida em 46 segundos, sem ajuda e sem nenhum clique recusado. O controlo percebe-se.

**O que o teste mostrou de fraco.** A pessoa não construiu nenhuma habitação. Sem moradores não há impostos, e a cidade foi à falência no turno 8. A janela inicial avisa disto, mas foi fechada em 6 segundos. Foi por isso que o nível 1 ganhou um guia (secção 15.8).

---

## 8. Parte 3: pesquisa de caminhos

A pesquisa responde a uma pergunta do jogo: **por onde passa a estrada de um edifício novo?** Os cinco algoritmos são código nosso, numa só função.

| Ficheiro | O que faz |
|---|---|
| `ecocity/pesquisa/caminhos.py` | A função `procurar`, com os cinco algoritmos. Não conhece o jogo |
| `ecocity/nucleo/estradas.py` | Traduz o mapa para um problema de pesquisa |
| `scripts/comparar_caminhos.py` | Mede os algoritmos em cidades aleatórias |

### 8.1 Uma só função para os cinco algoritmos ✅

**O que é.** Todos os algoritmos fazem o mesmo ciclo: tiram um nó da fronteira, vêem se é o objectivo e juntam os vizinhos. Só muda **que nó sai primeiro**.

| Algoritmo | Sai primeiro da fronteira | Prioridade |
|---|---|---|
| BFS | O mais antigo | ordem de chegada |
| DFS | O mais recente | ordem de chegada, ao contrário |
| UCS | O mais barato até agora | `g` |
| Gulosa | O que parece mais perto | `h` |
| A\* | O melhor total estimado | `g + w × h` |

**Porquê.** A comparação é justa: o resto do código é igual para todos. E vê-se numa linha o que distingue cada um.

**Rejeitado.** Cinco funções separadas. Repetiam o mesmo ciclo, e um erro podia existir só numa delas.

**Pergunta provável.** *"O BFS não usa uma fila simples?"* Usa uma fila FIFO. Uma fila de prioridade ordenada pela chegada dá exactamente a mesma ordem. É um pouco mais lenta, mas o número de nós é igual.

### 8.2 O objectivo testa-se ao expandir ✅

**O que é.** A pesquisa só acaba quando o objectivo **sai** da fronteira. Não acaba quando ele aparece lá.

**Porquê.** O primeiro caminho encontrado pode não ser o mais barato.

**Exemplo dos slides.** Arestas S–A 1, S–B 5, S–C 15, A–G 10, B–G 5, C–G 5. O UCS vê G primeiro por A, com custo 11. Continua, e G sai com custo **10**, por B.

### 8.3 Um nó expandido não volta a ser aberto ✅

**O que é.** É a versão "em grafo" dos slides. Cada nó expande-se uma vez no máximo.

**Porquê.** Garante que a pesquisa acaba sempre, mesmo com ciclos ou sem caminho. Sem caminho, devolve "sem solução".

**O preço.** O A\* só é óptimo se a heurística for **consistente**: nunca pode descer mais do que o custo do passo.

**Exemplo dos slides.** h(A)=8, h(B)=7, h(C)=0; arestas A–B 1, A–C 3, B–C 1, C–G 6. A heurística nunca exagera, mas não é consistente. O A\* devolve A-C-G com custo 9, e o melhor é A-B-C-G com 8. Um teste nosso repete este caso.

### 8.4 A estrada procura-se até à ponte ✅

**O que é.** A pesquisa parte da casa do edifício e vai até à entrada da ponte do próprio lado.

| Passo | Custo |
|---|:-:|
| Para uma rua que já existe | 1 |
| Para uma casa vazia, onde se faz rua nova | 3 |

O jogador paga 5 moedas por cada casa nova. Estes custos servem só para escolher o caminho.

**Porquê.** A ponte é o ponto comum das duas cidades. Com custos diferentes, o caminho aproveita as ruas feitas. Só constrói mais uma casa se isso poupar mais de 3 passos de viagem.

**Porque é que o BFS já não chega.** O BFS conta passos e não vê custos. Constrói rua nova mesmo ao lado de uma rua que já existe.

**Heurística.** `h = distância de Manhattan até à ponte × 1`. O passo mais barato custa 1, por isso `h` nunca exagera. Um passo muda a distância em 1 no máximo, por isso também é consistente.

**O que mudou.** O plano previa 1 e 10. Medimos em 25 cidades aleatórias e o peso `w` quase não se notava: com w = 5, só 20 % menos nós do que com w = 1. Com 1 e 3 são 48 % menos. As casas construídas são quase as mesmas: 2,43 por edifício em vez de 2,38.

**Consequência.** As ruas passam agora mais perto da ponte. A cidade de referência da Parte 1 precisou de mudar dois edifícios de sítio, e o IDS passou de 94,7 para 93,4.

**Rejeitado.** Parar na rua mais próxima. Todas as casas novas custariam o mesmo, o BFS seria óptimo e os custos não serviam para nada.

**Pergunta provável.** *"E se o custo da rua baixar para 0,5?"* A heurística passa a usar 0,5, porque lê o custo mínimo da configuração. Se ficasse em 1, podia exagerar e o A\* deixava de ser óptimo.

### 8.5 O algoritmo muda-se em `ia.toml` ✅

**O que é.** `algoritmo` e `peso_heuristica` decidem a estrada **real** do jogo, não só o desenho.

**Porquê.** Na defesa muda-se um número e vê-se outra estrada e outro preço.

**As casas em destaque continuam certas.** Com um algoritmo óptimo, um só UCS a partir da ponte dá o custo de todas as casas. Com um que não é óptimo, faz-se uma pesquisa por casa. Um teste confirma que o destaque e a jogada concordam nos cinco.

**Desempate.** Cada casa nova custa mais um milésimo. Se dois caminhos custarem o mesmo, ganha o que constrói menos. Assim o preço é sempre único.

### 8.6 Ver a pesquisa no mapa ✅

**O que é.** A tecla F2 mostra as casas exploradas pela ordem em que saíram da fronteira. O painel do Raio-X compara os cinco algoritmos para a casa por baixo do rato.

**Porquê.** Vê-se a diferença sem ler código: o UCS espalha-se e o A\* inclina-se para o lado da ponte. Está desligado por defeito, porque quem joga não precisa disto.

**Para mostrar na defesa.**

1. Abre o jogo, carrega em F2 e põe o rato na casa (3, 2): quarta coluna, terceira linha.
2. Fecha o jogo, muda `peso_heuristica` de `1.0` para `5` em `config/ia.toml` e abre-o outra vez.
3. Na mesma casa, o A\* passa de 37 para 10 nós. A estrada passa de 25 para 40 moedas.

Se escreveres mal o nome do algoritmo, o jogo não abre e diz quais são os nomes válidos.

### 8.7 O que medimos nesta parte ✅

**Uma casa.** Casa (3, 2) no início da partida. Um teste confirma os números do A\*.

| Algoritmo | Nós | Custo | Rua nova | Moedas |
|---|--:|--:|--:|--:|
| BFS | 79 | 25 | 8 | 40 |
| DFS | 55 | 127 | 42 | 210 |
| UCS (= A\* com w = 0) | 62 | 19 | 5 | 25 |
| Gulosa | 10 | 25 | 8 | 40 |
| **A\*, w = 1** | **37** | **19** | **5** | **25** |
| A\*, w = 2 | 25 | 19 | 5 | 25 |
| A\*, w = 5 | 10 | 25 | 8 | 40 |

**Muitas casas.** 1000 estradas em 100 cidades aleatórias, com `python -m scripts.comparar_caminhos`. Os valores são médias; "óptimas" é a percentagem de estradas com o menor custo.

| Algoritmo | Nós | Custo a mais | Óptimas |
|---|--:|--:|--:|
| BFS | 49,7 | 40 % | 29 % |
| DFS | 38,2 | 490 % | 11 % |
| UCS | 31,1 | 0 % | 100 % |
| Gulosa | 8,5 | 43 % | 29 % |
| **A\*, w = 1** | **15,5** | **0 %** | **100 %** |
| A\*, w = 2 | 12,4 | 1 % | 95 % |
| A\*, w = 5 | 8,5 | 21 % | 58 % |

Medido outra vez na Parte 11, porque as regras do jogo mudaram desde a Parte 3. As margens de erro estão em `resultados/RESULTADOS.md`, E1 e E2.

**O que mostra.** O A\* dá o mesmo custo do UCS com metade dos nós. A Gulosa é a que visita menos, mas paga mais em 3 de cada 4 estradas. Com w = 2, o A\* quase não perde qualidade. Com w = 5, comporta-se quase como a Gulosa.

**Porque é que w = 5 estraga tanto.** Cada passo na direcção da ponte baixa a estimativa em 5. Construir uma casa só custa 3. A pesquisa avança sempre para a ponte e ignora as ruas feitas.

**Tempo.** Todos demoram menos de 1 milésimo de segundo por estrada, em mediana. Num mapa tão pequeno o tempo varia muito, por isso comparamos os **nós**, que são sempre iguais.

**Confirmação.** Em 500 mapas aleatórios, o UCS e o A\* dão o mesmo custo que o NetworkX. Os exemplos dos slides dão 450 (Gulosa), 418 (A\*) e 10 (UCS), com a mesma ordem de visita.

**Pergunta provável.** *"Porque não usar w = 2, se é mais rápido?"* A poupança é de 3 nós, que não se sente. Em troca perdia-se a garantia de óptimo.

---

## 9. Parte 4: cidadãos autónomos

Até aqui a cidade tinha um "cidadão médio". Agora cada morador é um agente: percebe o seu bairro, escolhe para onde vai e decide se fica.

| Ficheiro | O que faz |
|---|---|
| `config/jogo.toml`, `[perfis]` e `[cidadaos]` | Pesos e destinos de cada perfil; paciência e memória |
| `ecocity/nucleo/trajectos.py` | O caminho de cada cidadão pelas ruas |
| `ecocity/agentes/cidadao.py` | Percepção, utilidade e escolha do destino |
| `ecocity/agentes/populacao.py` | Chegar, lembrar, mudar de habitação e sair |

### 9.1 Cada morador é um agente ✅

**O que é.** Uma habitação cheia tem 4 moradores, um de cada perfil. Cada um segue o ciclo da aula: **percebe, decide, age**.

| PEAS | No cidadão |
|---|---|
| Desempenho | A sua própria satisfação |
| Ambiente | A sua cidade |
| Actuadores | Ir a um destino, ficar em casa, mudar de habitação, sair da cidade |
| Sensores | Ar, parques e serviços perto de casa; água e luz; trajectos e vagas |

**Porquê.** O enunciado pede cidadãos com necessidades diferentes. Com uma média, uma cidade sem clínica parecia razoável. Com pessoas, vê-se quem fica mal.

**Percepção local.** O cidadão não vê o saldo, o IDS nem a cidade do rival. Só recebe uma ficha `Percepcao`, e a decisão usa apenas essa ficha.

**Pergunta provável.** *"Que tipo de agente é?"* Baseado em utilidade, com estado interno. Não é reactivo, porque compara opções e guarda memória. Não é de aprendizagem, porque os pesos nunca mudam.

### 9.2 A utilidade junta cinco desejos ✅

**O que é.** Cada opção recebe uma nota de 0 a 100:

```text
utilidade = soma de peso do perfil × nota de cada desejo
```

| Desejo | Nota | Depende do destino? |
|---|---|:-:|
| Trajecto | valor do destino × (1 − custo ÷ 24) | sim |
| Emprego | 1 se vai trabalhar, senão 0 | sim |
| Ar e verde | 60 % ar + 40 % ter um parque perto | não |
| Serviços | parte de escola, clínica e comércio que há perto | não |
| Água e luz | média do que a cidade consegue fornecer | não |

**O valor do destino** diz quanto ele interessa ao perfil. Para o trabalhador, o emprego vale 1 e o parque 0,3. Ficar em casa vale 0.

**Porquê.** Sem este valor, ir ao parque do lado era sempre melhor do que ir à escola. Com ele, o cidadão pesa a distância e a importância.

**Exemplo.** Trabalhador com ar 80, serviços 33, água e luz 100. O emprego fica a um custo de 10 e o parque a 4.

| Opção | Trajecto | Emprego | Resto | Utilidade |
|---|--:|--:|--:|--:|
| Trabalhar | 0,30 × 58 = 17,5 | 35 | 26,3 | **79** |
| Ir ao parque | 0,30 × 25 = 7,5 | 0 | 26,3 | **34** |
| Ficar em casa | 0 | 0 | 26,3 | **26** |

O resto é igual para todas: `0,10×80 + 0,10×33 + 0,15×100 = 26,3`.

**Rejeitado.** Regras fixas, como "o estudante vai sempre à escola". Não explicam o que faz se a escola estiver longe demais.

### 9.3 Quem chegou primeiro escolhe primeiro ✅

**O que é.** Os empregos têm vagas. Os cidadãos escolhem um a um, por ordem de chegada. Quem vem depois vê só as vagas que sobram.

**Porquê.** Cada cidadão decide por si, sem ninguém a mandar. E a mesma cidade dá sempre as mesmas escolhas.

**Rejeitado.** Calcular a melhor distribuição para todos. Seria uma decisão central, e deixava de haver agentes autónomos.

### 9.4 O trajecto segue as ruas, com A\* ✅

**O que é.** O cidadão anda pelas ruas até à porta do destino. Um passo custa 2. Se a casa do mapa estiver servida por uma paragem, custa 1.

**Porquê.** Antes, a distância era em linha e atravessava edifícios. Agora uma rua mal feita alonga o caminho de quem lá vive.

**Heurística.** Distância de Manhattan × passo mais barato que existe. Sem paragens é 2; com paragens é 1. Nunca exagera, por isso o A\* é óptimo.

**É a mesma função da Parte 3.** Só mudam os vizinhos e os custos. O algoritmo também vem de `ia.toml`: com DFS, os cidadãos dão voltas inúteis e os Transportes descem.

**Rapidez.** O trajecto só depende das ruas e das paragens. Se não mudarem, reaproveita-se o caminho já calculado.

### 9.5 A satisfação tem memória ✅

**O que é.** A utilidade é a nota de hoje. A satisfação junta o passado:

```text
satisfação = 0,5 × satisfação anterior + 0,5 × utilidade de hoje
```

**Porquê.** Um dia mau não faz ninguém mudar de vida. Vários dias maus fazem.

**Exemplo.** Um cidadão chega com 60 e a utilidade é sempre 20. A satisfação passa a 40, 30, 25, 22,5 e 21,3.

### 9.6 Três turnos mal: muda ou sai ✅

**O que é.** Abaixo de 30 de satisfação, o cidadão conta um turno mau. Ao terceiro seguido, decide:

1. Calcula a utilidade de viver em cada habitação com lugar.
2. Se a melhor for pelo menos 5 pontos acima da actual, muda-se.
3. Se não, sai da cidade.

**Exemplo.** O cidadão da secção 9.5 fica abaixo de 30 no terceiro turno. Muda ou sai no quinto.

**Porquê os 5 pontos.** Sem eles, andava a trocar de habitação por uma diferença que não se sente.

**Se a habitação for demolida,** os moradores procuram logo outra com lugar. Quem não encontra, sai.

### 9.7 Quem sai continua a contar ✅

**O que é.** A procura é o total de pessoas que quiseram viver na cidade até hoje. Quem saiu gastou a sua vez e não é substituído. Na Qualidade de vida e nos Transportes, conta zero:

```text
qualidade de vida = soma das utilidades ÷ (moradores + quem saiu)
```

**Porquê.** Com uma média simples, a nota **subia** quando os infelizes iam embora. O jogo ensinava a expulsar os idosos.

**Exemplo.** Três moradores com 80 e um com 20: média 65. Se o último sair, a média simples dava 80. Assim dá `240 ÷ 4 = 60`.

**O que mudou.** No início, a regra só valia para a Qualidade de vida. Medimos, e os Transportes **subiam** de 78 para 81 quando saíam 3 pessoas, porque eram as de pior trajecto. Isso anulava a perda. Agora a regra vale para os dois.

### 9.8 A nota da cidade usa a utilidade de hoje ✅

**O que é.** A Qualidade de vida usa a utilidade, não a satisfação com memória. A satisfação serve para decidir mudar ou sair.

**Porquê.** O jogador constrói uma clínica e vê logo a nota subir. O rival também precisa de ver o efeito para comparar jogadas.

**Os Transportes** passam a ser a média da nota do trajecto de todos os que vieram. Quem fica em casa e quem saiu contam zero.

**Só paga imposto de emprego quem trabalha.** Estudantes e idosos não trabalham. Por isso, o imposto por empregado subiu de 6 para 10. Com 6, a cidade de referência já não se completava em 20 turnos. A Parte 13 baixou-o para 4 e deu rendimento à indústria (secção 18.3).

### 9.9 Ver os cidadãos no mapa ✅

**O que é.** Cada cidadão anda no mapa entre a habitação e o destino escolhido, pelo caminho do A\*. Cada perfil tem a sua figura. Ao clicar numa figura ou numa habitação, abre-se a ficha: desejos, opções com a utilidade de cada uma, e a escolhida.

**Porquê.** A animação é a decisão real, não um enfeite. A ficha é o Raio-X do cidadão.

**Uma volta acaba sempre antes de começar outra.** Se a escolha mudar a meio do caminho, a figura não salta. Só recomeça logo se a habitação ou o destino desaparecerem.

**O que a ficha não mostra.** Cabem 5 opções: as melhores e ficar em casa. O número total de opções comparadas aparece por baixo.

**Para mostrar na defesa.**

1. Clica numa habitação. Lê a ficha: "escolheu esta opção porque tem a maior utilidade".
2. Clica outra vez para passar ao morador seguinte. A mesma habitação dá notas diferentes a perfis diferentes.
3. Muda um peso em `[perfis]` de `config/jogo.toml` e abre o jogo outra vez. Se os pesos não somarem 1, o jogo não abre e diz porquê.

### 9.10 O que medimos nesta parte ✅

| Medida | Resultado |
|---|---|
| Um turno com 48 cidadãos, sem nenhum caminho guardado | 11 milésimos de segundo; o limite era 200 |
| O mesmo, com os caminhos já guardados | 6 milésimos |
| Imagens por segundo, com as duas cidades cheias | cerca de 380, sem limite |
| Cidade de referência, por uma boa ordem | 24 moradores, ninguém sai, IDS 92,8 |
| A mesma cidade, pela ordem da Parte 3 | 3 pessoas saem, IDS 85,0 |
| A ordem da Parte 3, mas com o parque primeiro | ninguém sai, IDS 89,3 |

**O que mostra.** A ordem de construção passou a contar. As três cidades acabam com os mesmos 20 edifícios. No início não há água, luz nem serviços, e os idosos e os estudantes são os que mais sofrem. Um parque logo no primeiro turno chega para os manter até vir o resto.

**Partidas ao acaso.** Em 1000 partidas, 26 % das pessoas que chegaram saíram (1939 em 7525). Só houve 50 mudanças de habitação: num bairro mau, as outras habitações costumam ser más também.

**O algoritmo nota-se.** Na cidade de referência no turno 19, trocar o A\* pelo DFS em `ia.toml` baixa os Transportes de 87 para 79. O BFS e a Gulosa dão o mesmo que o A\*: há poucas ruas e quase só um caminho possível.

**Limitações a assumir.**

- Os pesos e os valores dos destinos são escolhidos por nós. Não vêm de um inquérito.
- Cada cidadão faz uma só saída por turno.
- Escolas e clínicas não têm limite de pessoas.

---

## 10. Parte 5: CSP, plano urbano

O CSP responde a uma pergunta do jogo: **onde cabem os próximos edifícios, todos ao mesmo tempo?** O resolvedor é código nosso.

| Ficheiro | O que faz |
|---|---|
| `ecocity/csp/problema.py` | O que é um CSP: variáveis, domínios e restrições. Não conhece o jogo |
| `ecocity/csp/resolvedor.py` | *Backtracking* com MRV, *forward checking* e AC-3 |
| `ecocity/csp/conflitos.py` | Conflitos mínimos, a pesquisa local usada para comparar |
| `ecocity/csp/plano_urbano.py` | Traduz a cidade para um CSP e explica o resultado |
| `ecocity/interface/planeamento.py` | O plano do jogador, por trás do botão "Onde construir?" |

### 10.1 O problema: colocar até 4 edifícios ✅

**O que é.** Cada edifício do plano é uma variável. O seu domínio são as casas livres que se conseguem ligar à ponte.

| Família | Regra | Tipo | Pode relaxar-se? |
|---|---|---|:-:|
| Ligação | Há caminho livre até à ponte | Unária | não |
| Espaço | Dois edifícios não ocupam a mesma casa, nem a rua um do outro | Binária | não |
| Poluição | Indústria e central a 3 casas ou mais de habitações e escolas | Unária e binária | sim |
| Serviço | Escola a 5 casas ou menos de uma habitação; clínica a 6 | Unária, binária ou de várias variáveis | sim |
| Água | ETA a 2 casas ou menos do rio | Unária | sim |
| Orçamento | A soma dos custos cabe no dinheiro previsto | Global | sim |

**Porquê estes tipos.** Se a habitação já existe no mapa, a regra olha só para um edifício: é unária. Se a habitação também está no plano, a regra liga dois: é binária.

**São conselhos, não leis do jogo.** O jogador pode construir uma indústria ao lado de uma habitação. O CSP é que não o recomenda.

### 10.2 A rua de um não passa por cima do outro ✅

**O que é.** A família Espaço olha também para as ruas. Se a estrada do edifício A passa pela casa X, o edifício B não pode ficar em X.

**Porquê.** O plano só previa "não ocupam a mesma casa". Não chegava: ao construir A, a rua nova ocupava o lugar de B, e o plano ficava impossível.

**Será que chega?** Cada rua nova muda o mapa, e o A\* pode escolher outro caminho para o edifício seguinte. Construímos 681 planos por ordem, no jogo real. Nenhum falhou e nenhum custou mais do que o previsto. É uma medição, não uma demonstração.

### 10.3 Uma restrição sabe responder com o plano a meio ✅

**O que é.** Cada restrição tem uma função `possivel(atribuição)`. Recebe os edifícios já colocados e responde "não" quando já não há maneira de cumprir a regra.

**Porquê.** A mesma função serve para uma regra de dois edifícios e para uma de quatro. O resolvedor não precisa de casos especiais.

**Exemplo.** Orçamento de 300. Já se gastaram 200, e o edifício que falta custa pelo menos 120. A soma mínima é 320, por isso a resposta é "não" antes de o colocar.

### 10.4 As três ajudas ligam-se em separado ✅

**O que é.** `mrv`, `forward_checking` e `ac3`, em `ia.toml`. Com as três desligadas, fica o *backtracking* simples dos slides.

**Porquê.** Assim mede-se o efeito de cada uma. E na defesa desliga-se uma e vê-se o número de nós a mudar.

**O que é um nó.** Uma tentativa: pôr um valor numa variável. **Um retrocesso** é uma variável que ficou sem valores e obriga a voltar à anterior.

**Exemplo: o que o AC-3 vê e o *forward checking* não.** Mapa da Austrália com 2 cores. WA, NT e SA são vizinhos uns dos outros.

1. WA = vermelho. O *forward checking* risca o vermelho em NT e em SA. Ambos ficam só com verde, e ele continua.
2. O AC-3 compara NT com SA. São vizinhos e só têm verde. **Descobre logo que é impossível.**

Para provar que 2 cores não chegam, o simples precisa de 10 nós, o *forward checking* de 4 e o AC-3 de 2.

**Um erro que os testes apanharam.** Com as duas ajudas ligadas, o AC-3 só revia os vizinhos de WA. O *forward checking* já tinha riscado NT e SA, e ninguém os comparava. Agora o AC-3 parte de todas as variáveis que perderam valores.

### 10.5 Primeiro as casas com menos rua nova ✅

**O que é.** O resolvedor experimenta as casas por esta ordem: menos casas de rua nova primeiro.

**Porquê.** O CSP diz se uma solução é válida, não se é a melhor. Com esta ordem, a primeira que encontra já é barata. Escolher a melhor é trabalho do Minimax, na Parte 7.

### 10.6 O dinheiro previsto ✅

```text
orçamento = saldo + receita por turno × (edifícios do plano − 1)
```

**Porquê.** Só se constrói um edifício por turno. Quando chega ao quarto, a cidade já recebeu três vezes. Com um só edifício, o orçamento é o saldo.

**Limitação.** A receita muda com o que se constrói. É uma estimativa.

### 10.7 Sem solução, diz o que relaxar ✅

**O que é.** Se não há solução, retira-se uma família de cada vez e resolve-se outra vez. As que devolvem uma solução são o conselho. Se nenhuma chegar sozinha, tentam-se duas, e assim por diante.

**Porquê.** "Impossível" não ajuda ninguém. "Impossível por causa da distância à indústria" diz o que fazer.

### 10.8 Há um limite de nós ✅

**O que é.** O resolvedor desiste depois de `max_nos` tentativas e di-lo. "Desisti" e "não há solução" são respostas diferentes.

**Porquê.** Com as três ajudas desligadas, um caso impossível podia demorar horas e parar a janela. O limite é em nós e não em segundos, para dar o mesmo em qualquer computador.

### 10.9 Conflitos mínimos: a comparação ✅

**O que é.** Começa com todos os edifícios colocados ao acaso. Escolhe um que viole regras e muda-o para a casa com menos violações. Repete.

**Porquê não o usamos no jogo.** Nunca consegue provar que não há solução: só pára por cansaço. E o jogo precisa dessa prova para dar o conselho da secção 10.7.

### 10.10 O botão "Onde construir?" ✅

**O que é.** Abre o plano. O jogador escolhe até 4 edifícios no menu, e o mapa mostra onde cabem todos. As casas eliminadas têm a cor da regra que as eliminou.

**Como se usa.** Clica numa casa numerada para construir. O edifício sai do plano e os outros ficam no mesmo sítio. O botão direito tira o último, e Esc fecha o plano.

**Porquê até 4 e não só um.** Com um só edifício não há CSP: basta riscar casas. O interesse está em os edifícios dependerem uns dos outros.

**O motivo vem do cálculo.** O mapa pergunta às mesmas restrições que o resolvedor usou. Não há um segundo código a explicar.

### 10.11 Para mostrar na defesa ✅

1. Abre o jogo, carrega em F3 e escolhe, por esta ordem, indústria, escola e habitação. O painel diz **3 nós**.
2. Clica na linha da indústria. As casas a vermelho ficam perto demais da habitação ou da escola.
3. Fecha o jogo. Em `config/ia.toml`, muda `distancia_poluentes` de 3 para 12. Repete o plano: passa a **5 nós**.
4. Desliga `mrv`, `forward_checking` e `ac3`, pondo `false`. Repete o plano: passa a **684 nós**.
5. Num plano novo, no início da partida, junta só uma escola. Não há solução, e o painel diz o que relaxar.

Cada edifício que se junta refaz o plano, e as casas da resposta anterior tentam-se primeiro. Por isso, outra ordem dá outros números.

Um teste confirma os números dos passos 1, 3 e 4.

### 10.12 O que medimos nesta parte ✅

**Está certo?** Em 900 planos de cidades aleatórias, o nosso resolvedor e o OR-Tools concordaram sempre em haver ou não solução. Todos os nossos planos passaram num verificador que não usa o nosso módulo. Em 300 problemas pequenos, a força bruta também concorda, com as 8 combinações de ajudas.

**Que ajuda conta mais?** 200 planos de 4 edifícios, com `python -m scripts.comparar_csp --planos 200`. O limite foi de 20 000 nós.

| Técnica | Nós, com solução | Nós, sem solução | Impossíveis provados |
|---|--:|--:|--:|
| Simples | 8,6 | 2708,0 | 81 de 90 |
| + MRV | 8,5 | 15,9 | 90 de 90 |
| + *Forward checking* | 4,0 | 67,7 | 90 de 90 |
| + AC-3 | 4,0 | 23,3 | 90 de 90 |
| MRV + *forward checking* | 4,0 | 15,9 | 90 de 90 |
| As três | 4,0 | 15,9 | 90 de 90 |
| Conflitos mínimos | 2,7 mudanças | desiste | 0 de 90 |

**O que mostra.**

- **Quando há solução, o problema é fácil.** Há perto de 100 casas para 4 edifícios. O simples também acerta.
- **As ajudas ganham nos casos impossíveis.** É aí que o simples tem de tentar tudo, e em 9 de 90 não acabou.
- **O AC-3 não ganhou nada aqui.** MRV com *forward checking* gasta os mesmos nós e menos tempo: 0,6 milésimos de segundo em vez de 2,4. O AC-3 ganha em mapas como o da Austrália, em que as variáveis se apertam umas às outras.
- **Menos nós não é menos tempo.** O simples demora 0,03 milésimos quando há solução. Cada nó das ajudas custa mais.

**Tempo no jogo.** O plano completo, com a explicação, demora 9 milésimos de segundo em mediana e 43 no pior de 120 casos.

**Pergunta provável.** *"Se o AC-3 não ajuda, porque está ligado?"* Porque não se nota no jogo, e protege se as regras apertarem. Desliga-se em `ia.toml`.

**Limitações a assumir.**

- O CSP encontra um plano válido, não o melhor.
- O dinheiro previsto é uma estimativa. Perto do fim da partida, o plano não avisa que já faltam turnos para tudo.
- As distâncias são escolhidas por nós.
- O adversário pode ocupar uma casa da margem. Por isso o plano refaz-se em cada jogada.

---

## 11. Parte 6: lógica, o conselheiro Willfredy

A lógica responde a uma pergunta do jogo: **o que está mal na cidade, porquê, e que edifício ajuda?** O motor é código nosso.

| Ficheiro | O que faz |
|---|---|
| `config/conhecimento.toml` | As regras e as frases. É aqui que se acrescenta conhecimento |
| `ecocity/logica/termos.py` | Factos, variáveis e unificação. Não conhece o jogo |
| `ecocity/logica/motor.py` | Encadeamento para a frente, com a prova de cada facto. Não conhece o jogo |
| `ecocity/logica/conhecimento.py` | Lê o ficheiro de regras e apanha os enganos |
| `ecocity/logica/percepcao.py` | Transforma os números da cidade em factos |
| `ecocity/logica/conselheiro.py` | O Willfredy: junta tudo, dá conselhos e monta o "Porquê?" |
| `ecocity/interface/conversa.py` | O que está aberto no painel: a lista ou uma explicação |
| `ecocity/interface/conselheiro.py` | Desenha o painel |

É o **agente lógico** do Capítulo IV, com as mesmas quatro peças:

| Slides | No EcoCity |
|---|---|
| Percepção | `percepcao.py` |
| Base de conhecimento | `conhecimento.toml` mais os factos do turno |
| Motor de inferência | `motor.py` |
| Acção | O conselho que o Willfredy dá |

### 11.1 Uma regra é uma linha de texto ✅

**O que é.** Cada regra escreve-se assim, em `conhecimento.toml`:

```toml
R3 = "RiscoSaude(h) e Falta(clinica, h) => Urgente(clinica, h)"
```

**Como se lê.** Uma só letra minúscula é uma **variável**. Tudo o resto é um nome fixo. Aqui, `h` é uma habitação qualquer e `clinica` é sempre a clínica.

**Porquê.** É quase igual ao que se escreve no quadro. E acrescentar uma regra é acrescentar uma linha.

**Rejeitado.** Regras em Python: obrigavam a mexer no código. Símbolos `∧` e `→` no ficheiro: não estão no teclado.

### 11.2 A unificação trata os dois lados por igual ✅

**O que é.** `unificar(a, b)` devolve as trocas que tornam dois factos iguais, ou "não dá".

| Um lado | Outro lado | Resultado |
|---|---|---|
| `Ensina(x, IA)` | `Ensina(João, IA)` | `x = João` |
| `Defice(energia, d)` | `Defice(agua, d1)` | não dá: `energia` ≠ `agua` |
| `Gosta(x, x)` | `Gosta(Ana, Rui)` | não dá: `x` não pode ser os dois |

**Limitação.** Um argumento é uma variável ou um nome, nunca outro termo com parênteses. Não faz falta no jogo e é o que garante que o motor pára (secção 11.4).

### 11.3 O motor trabalha por voltas ✅

**O que é.** Em cada volta, o motor experimenta todas as regras com os factos que já tem. No fim da volta, junta os factos novos. Pára quando uma volta não dá nada de novo.

**Exemplo.** Os três passos da clínica, com uma habitação `h1`:

| Volta | Regra | Facto novo |
|:-:|---|---|
| 1 | R1 | `ArPoluido(h1)` |
| 2 | R2 | `RiscoSaude(h1)` |
| 3 | R3 | `Urgente(clinica, h1)` |
| 4 | nenhuma | pára |

**Porquê para a frente e não para trás.** Para trás parte de uma pergunta: "é urgente uma clínica?". O Willfredy não sabe que pergunta fazer. Quer saber **tudo** o que está mal, por isso parte dos factos.

### 11.4 O motor pára sempre ✅

**O que é.** Mesmo com regras em círculo, como `A(x) => B(x)` e `B(x) => A(x)`, o motor termina.

**Porquê.** Uma regra nunca inventa nomes. Todas as variáveis da conclusão têm de aparecer nas premissas, e o leitor do ficheiro recusa as outras. Com nomes finitos há um número finito de factos. Cada volta junta pelo menos um, por isso acabam.

**A explicação também não anda em círculo.** Guarda-se a volta em que cada facto nasceu. A primeira prova de um facto só usa factos de voltas anteriores. É essa que se segue em cada ramo.

**Um facto pode ter várias razões.** O motor guarda todas, com a mais curta primeiro. O risco de saúde pode vir de não haver um parque (R2) e de lá viver um idoso (R6). O painel diz "e por mais 1 razão", e um clique mostra-a. Resolver só uma razão pode não chegar.

### 11.5 A percepção transforma números em factos ✅

**O que é.** Um limiar separa "está mal" de "está bem". Cada facto guarda a medida que o justifica.

```text
Números:  a cidade produz 10 de energia e gasta 14
Facto:    Defice(energia, d1)      medida: "produz 10, gasta 14"
```

**Porquê guardar a medida.** O "Porquê?" acaba sempre em números que se vêem no ecrã. Quem duvida pode confirmar.

**Os limiares estão em `ia.toml`, em `[logica]`.** As distâncias são as de `jogo.toml`: o Willfredy usa as mesmas que os cidadãos.

**Também percebe o catálogo.** `Produz(eta, agua)`, `Emite(industria)` e `Precisa(idoso, clinica)` são verdade em qualquer partida. É a pequena **ontologia** do jogo: o que existe e como se relaciona. Graças a ela, a R12 serve para a energia, a água, o alojamento e o emprego.

### 11.6 Sem negação dentro do motor ✅

**O que é.** Não há "não" nas regras. Quando a falta de algo importa, a percepção cria um facto com nome próprio: `Falta(clinica, h)`, `PoluicaoBaixa(d)`, `RioEstavel(rio)`.

**Porquê.** Com "não", juntar um facto podia tornar falsa uma conclusão já tirada. Assim, um facto novo só pode dar **mais** conclusões. O resultado não depende da ordem das regras.

### 11.7 Quatro tipos de conselho ✅

| Conclusão | Quer dizer |
|---|---|
| `Urgente(t, x)` | Constrói `t` já; é para `x` |
| `Recomenda(t, x)` | Construir `t` ajuda `x` |
| `Evita(t, d)` | Agora, `t` faz mal à cidade `d` |
| `Poupa(t, d)` | `t` é urgente, mas ainda não há dinheiro |

**`t` é sempre um edifício do catálogo.** Na Parte 7, o rival usa estes conselhos para escolher os tipos que entram no CSP.

**A ordem da lista.** Primeiro os urgentes, depois o que evitar, o que convém e para que poupar. Em cada grupo, vem primeiro o que afecta a cidade toda; depois, o que serve mais habitações.

**O Willfredy não se contradiz.** Nunca diz "constrói" e "evita" para o mesmo edifício. As regras que o recomendam exigem `PoluicaoBaixa`; as que o evitam exigem `PoluicaoAlta`. Um teste confirma-o em 12 partidas ao acaso.

### 11.8 Mudou em relação ao plano ✅

- **R1 ganhou uma premissa, `ArFraco(h)`.** O plano dizia que uma indústria perto chega para o ar ser poluído. No jogo, um parque ou uma reciclagem ao lado podem limpar esse ar. Sem a medida, o Willfredy podia dizer uma coisa falsa.
- **`SemVerde(h)` e `SemClinica(h)` passaram a `Falta(parque, h)` e `Falta(clinica, h)`.** Assim, uma só regra com uma variável serve para todos os serviços.
- **`mangal` passou a `parque`,** o nome do edifício no catálogo. O conselho diz se é para o rio.

### 11.9 Enganos no ficheiro dão erro claro ✅

**O que é.** Ao abrir o jogo, o ficheiro é verificado: forma da regra, número de argumentos, e se cada nome existe.

**Porquê.** Uma regra com `Falta(clinca, h)` está bem escrita, mas nunca dispara. Sem aviso, só se descobria na defesa.

**Exemplo.** `conhecimento.toml: R40: não existe 'clinca'. Querias dizer clinica?`

**Apagar uma regra não é um engano.** Sem a R1 ninguém conclui `ArPoluido`, mas o nome tem uma frase no ficheiro, por isso é conhecido. O jogo abre, e as regras que dependiam dela não disparam.

### 11.10 O painel do Willfredy ✅

**O que é.** O botão "Willfredy" (F4) abre a lista de conselhos. Um clique num conselho mostra o "Porquê?". O mapa realça as casas de que a explicação fala. O número no botão diz quantos edifícios são urgentes.

**Como se lê o "Porquê?".** Cada linha é verdade porque são verdade as que tem por baixo. À direita está a regra. As linhas apagadas são o que a percepção viu, com a medida. Se a explicação não couber, os ramos de baixo dobram-se em "[…]" e abrem-se com um clique.

**Porquê não falar sem ser chamada.** A decisão é do jogador. O número chama a atenção sem interromper.

### 11.11 Para mostrar na defesa ✅

1. Abre o jogo. Constrói uma indústria na casa (4, 5): quinta coluna e sexta linha, a contar da esquerda e de cima.
2. No turno seguinte, constrói uma habitação na casa (6, 5), duas casas à direita. Carrega em F4.
3. A clínica está como **Urgente**. Clica nela: vês **R3, R2 e R1**, e o mapa realça a habitação e a indústria.
4. Fecha o jogo. Em `config/conhecimento.toml`, põe um `#` antes da R1. Repete: a clínica passa de "Urgente" a "Convém", só porque lá vive um idoso.
5. Tira o `#` e acrescenta, por baixo da R38: `R40 = "RiscoSaude(h) => Urgente(parque, h)"`. Repete: agora o parque também é urgente.

As casas contam-se a partir de 0, e o "Porquê?" mostra-as assim. Um teste repete estes passos com 10 sorteios diferentes do rival.

### 11.12 O que medimos nesta parte ✅

**Está certo?** O motor prova `Mortal(Sócrates)` e `Criminoso(West)`, os exemplos das aulas. Em 300 bases de regras ao acaso, muitas em círculo, dá o mesmo que a força bruta. A força bruta troca as variáveis por todos os nomes possíveis.

**Os conselhos são bons?** 100 partidas contra o Aleatório, com `python -m scripts.medir_logica --partidas 100`. O agente Reactivo, da Parte 7, faz sempre o primeiro conselho que consegue pagar.

| Quem joga | IDS médio | Vitórias |
|---|--:|--:|
| Reactivo: segue o Willfredy | **80,5** | 100 de 100 |
| Aleatório | 11,9 | 49 de 100 |

**O adversário é fraco.** Isto mostra que os conselhos fazem sentido, não que ganhem a um bom jogador.

**Quanto trabalha?** Em 2294 cidades dessas partidas:

| Medida | Média | Máximo |
|---|--:|--:|
| Factos percebidos | 53,3 | 101 |
| Conclusões | 10,2 | 53 |
| Voltas que deram factos novos | 2,2 | 4 |
| Tempo, em milésimos de segundo | 0,5 (mediana) | 8,1 |

**Quatro regras nunca dispararam:** R5, R17, R18 e R21. Precisam de um rio degradado ou de uma cidade a perder dinheiro por falta de emprego. A jogar ao acaso isso não apareceu. Os testes montam essas cidades e confirmam que disparam.

**Pergunta provável.** *"Porque não usar só a lógica para jogar?"* Ela sabe que tipo de edifício falta, mas não onde o pôr nem o que o adversário fará. É por isso que vêm a seguir o CSP e o Minimax.

**Pergunta provável.** *"E se um limiar estiver errado?"* A conclusão sai errada, mas vê-se logo: o "Porquê?" mostra a medida. A lógica não tem meio-termo: um ar de 69 é fraco e um de 70 não é.

**Limitações a assumir.**

- Só sabe o que está nas regras. As regras e os limiares são escolhidos por nós.
- Não há graus de certeza: um facto é verdade ou não é.
- Os conselhos olham para hoje. Não avisam que já faltam poucos turnos para um edifício compensar.
- O preço não inclui a estrada, porque depende da casa.

---

## 12. Parte 7: rival e modo demonstração

O rival deixa de jogar ao acaso. Junta a lógica, o CSP, o Minimax e o A\* numa só decisão, e o Raio-X mostra-a.

| Ficheiro | O que faz |
|---|---|
| `ecocity/pesquisa/minimax.py` | Minimax com cortes alfa-beta. Não conhece o jogo |
| `ecocity/agentes/registo.py` | `RegistoDecisao`, a ficha de cada jogada |
| `ecocity/agentes/sitios.py` | Dá pontos a cada casa livre |
| `ecocity/agentes/candidatas.py` | As jogadas que vale a pena comparar |
| `ecocity/agentes/reactivo.py` | O agente reactivo |
| `ecocity/agentes/rival.py` | Os agentes Utilidade e Minimax, e o valor de um estado |
| `ecocity/agentes/presidentes.py` | A lista dos agentes que se podem escolher (na Parte 9 juntou-se o Q-learning) |
| `ecocity/nucleo/cenario.py` | Um começo diferente para cada semente |
| `ecocity/interface/demonstracao.py` | Pausa, passo, velocidade e escolha dos agentes |
| `ecocity/interface/comandos.py` | A barra da demonstração |
| `ecocity/interface/inicio.py` | A janela inicial |
| `ecocity/interface/raio_x.py` | Desenha o Raio-X |
| `scripts/torneio.py` | Partidas entre agentes, sem janela |
| `scripts/medir_minimax.py` | Compara o Minimax com e sem cortes |

### 12.1 Quatro agentes, do mais simples ao mais completo ✅

| Agente | Como decide | Tipo, nos slides |
|---|---|---|
| Aleatório | Sorteia uma acção permitida | Referência |
| Reactivo | Faz o primeiro conselho da lógica que consegue pagar | Reactivo simples |
| Utilidade | Escolhe a jogada que deixa a **sua** cidade com maior IDS | Baseado em utilidade |
| Minimax | Imagina a sua jogada, a tua resposta e a sua jogada seguinte | Utilidade com pesquisa |

**Porquê os quatro.** Cada um acrescenta uma só ideia ao anterior. Quando um ganha a outro, sabe-se que ideia o fez ganhar.

**Comparação justa.** O Utilidade e o Minimax recebem **as mesmas candidatas**. Só muda o que fazem com elas.

### 12.2 O Minimax não conhece a cidade ✅

**O que é.** `minimax.py` recebe um "jogo" com cinco perguntas: que jogadas há, o que acontece depois de uma, de quem é a vez, se acabou, e quanto vale.

**Porquê.** O mesmo código joga ao **jogo do galo**, onde se sabe a resposta certa: quem joga bem nunca perde. Se passa aí, o algoritmo está certo. Um erro que apareça na cidade está na cidade.

### 12.3 Primeiro a 1 jogada, depois a 2, depois a 3 ✅

**O que é.** O rival procura três vezes, cada vez mais fundo. Chama-se **aprofundamento iterativo**.

**Porquê.**
- A volta curta diz que jogadas parecem melhores. A volta longa começa por essas e corta mais.
- Há um limite de estados visitados (`max_nos_minimax`). Se acabar a meio, fica a resposta da volta anterior, que está completa.

**Há dois limites:**

| Limite | Valor | Onde se usa | Para que serve |
|---|---|---|---|
| Estados visitados (`max_nos_minimax`) | 250 | Sempre | A mesma semente dá a mesma partida |
| Tempo (`prazo_ms`) | 1,2 segundos, desde o início da decisão | Só no jogo ao vivo | Responder a tempo num computador ocupado |

**Porquê o principal é em estados.** Num computador lento, o mesmo tempo dá para menos contas e a jogada podia ser outra. Os torneios e os testes não usam o prazo, por isso repetem-se em qualquer computador.

**Limitação.** Se o prazo cortar uma procura ao vivo, a partida pode não se repetir. O painel mostra sempre a quantas jogadas à frente o rival chegou.

### 12.4 Três jogadas à frente, e não duas ✅

**Mudou em relação ao plano.** A profundidade era 2.

**Porquê.** Com 2, o rival vê a sua jogada e a tua resposta. Mas as cidades tocam-se pouco: só no rio, nas margens e no ar perto delas. A tua resposta quase não depende do que ele fez, e o Minimax jogava igual ao Utilidade. Com 3, vê também a **sua** jogada seguinte e percebe que uma construção prepara outra.

### 12.5 Quanto vale um estado ✅

```text
valor = IDS do rival − IDS do adversário + 0,1 × saúde do rio − multa se dever dinheiro
```

- Rio morto: −1000. Perdem os dois, por isso é o pior que há.
- Falência do rival: −1000. Falência do adversário: +1000.
- Saldo negativo: −20 pontos, ou +20 se for o do adversário.

**Exemplo.** O rival tem 74, tu tens 70 e o rio está a 100: 74 − 70 + 10 = **14**.

Os pesos estão em `ia.toml`, em `[minimax]`.

### 12.6 Só 8 jogadas em cada nível ✅

**O que é.** Uma cidade tem mais de 500 jogadas permitidas. Três níveis seriam mais de 100 milhões de finais. O rival só compara 8, por esta ordem:

1. Os edifícios que a **lógica** pede, cada um na melhor casa.
2. Os mesmos edifícios, na segunda melhor casa.
3. Outros edifícios, se ainda houver lugar.
4. Demolir o edifício próprio que mais polui as habitações, se houver.
5. Poupar, sempre.

**Onde entra o CSP.** O rival junta os 4 primeiros pedidos num plano e o resolvedor da Parte 5 dá uma casa a cada um. Assim, o edifício de hoje não ocupa o lugar do de amanhã. Se não couberem os 4, tira o último e volta a tentar.

**Nas jogadas imaginadas** não há plano conjunto, que é lento. Aplicam-se só as regras de cada edifício sozinho.

**Limitação.** Se a melhor jogada não estiver nas 8, o rival nunca a vê.

### 12.7 Cada casa tem pontos ✅

**O que é.** Uma casa ganha pontos por servir habitações e por limpar ar sujo. Perde por ficar longe, por ter ar mau e por exigir rua nova. Os pesos estão em `ia.toml`, em `[sitios]`.

**Para que serve.** Só para **ordenar**: as melhores casas entram nas 8. Quem decide é o Minimax. É uma heurística, como no A\*: orienta a procura.

### 12.8 Não se tranca a si próprio ✅

**O que é.** O rival recusa uma casa se, depois de construir, a rua chegar a menos de 12 casas livres.

**Porquê.** Aconteceu nos testes. Um agente que só seguia os conselhos encheu os dois lados da avenida. No turno 11 já não havia por onde fazer rua, e passou metade da partida sem construir, com mais de 800 moedas.

**Porque não bastava o Minimax.** O problema só se nota muitos turnos depois, e ele só vê 3 jogadas.

### 12.9 Duas contas aproximadas, e uma exacta mais rápida ✅

**Aproximadas, só durante a pesquisa:**
- O trajecto de um cidadão não se procura com A\*. Supõe-se uma rua a direito: distância × custo médio de um passo nas duas pontas. Conta se há uma paragem perto.
- Os eventos só entram nas contas depois de anunciados (secção 15.3).

**Exacta.** Os cidadãos só voltam a decidir se mudou algo de que dependem. Antes, faziam as mesmas contas cerca de 8 vezes por turno. Os resultados do jogo são iguais até à última casa decimal.

**A memória também demora.** O Python pára de vez em quando para procurar memória que já não serve. A meio da pesquisa não encontra nada e perde tempo. O rival adia essa procura e, no fim, deita fora os futuros que imaginou.

### 12.10 Cada semente é um começo diferente ✅

**O problema.** O Reactivo, o Utilidade e o Minimax não usam o acaso. Entre dois deles, todas as partidas seriam a mesma, e 100 sementes não provavam nada.

**O que é.** Na demonstração e no torneio, cada cidade começa com 3 edifícios já feitos, sorteados pela semente. A cidade 2 é o **espelho** da cidade 1.

**Porquê assim.** Ninguém começa com vantagem, e todas as jogadas da partida são decididas pelos agentes. Além disso, cada começo joga-se duas vezes, com os lados trocados.

**Rejeitado.** Sortear as primeiras jogadas: o Raio-X não as podia explicar.

**Contra ti** o mapa começa vazio, como até agora.

### 12.11 A ficha escreve-se durante a decisão ✅

**O que é.** `RegistoDecisao` guarda a cidade antes da jogada, os conselhos da lógica, o plano do CSP, os valores do Minimax e a jogada. O painel só lê.

**Uma técnica que o agente não usa fica vazia.** No Reactivo, o painel diz que não comparou jogadas. Não inventa.

**A palavra "até".** Um corte alfa-beta pára as contas quando já sabe que a jogada não ganha. O valor exacto fica por saber. O painel escreve "até 13,9": vale isso ou menos.

### 12.12 O rival pensa sem parar a janela ✅

**O que é.** A decisão corre em segundo plano (noutra *thread*). Os cidadãos continuam a andar. Se recomeçares a partida a meio, a resposta antiga deita-se fora.

**Porquê.** Meio segundo com a imagem parada parece uma avaria.

**Mudou na Parte 12.** Pensa noutro processo, e não noutra *thread*. Ver 17.9.

**Nos testes** pensa em primeiro plano, para não dependerem do tempo.

### 12.13 A demonstração ✅

**O que é.** No início escolhe-se **Jogar** ou **Demonstração**. Na demonstração escolhem-se os dois agentes e a semente. A barra de baixo troca os edifícios por: pausa, uma jogada de cada vez, velocidade e voltar ao início.

**Pode voltar-se atrás no Raio-X.** As setas mostram a decisão de qualquer jogada já feita, e o mapa volta a ser o que o agente viu. Funciona também depois de a partida acabar. É o que se faz na defesa quando pedem "explique esta decisão".

### 12.14 O que medimos ✅

**Mudou na Parte 13.** Estes números são da economia antiga. Os actuais estão nas secções 16.8 e 16.11: o Minimax vence o Utilidade em 71 %, e os cortes poupam 59 %.

**Torneios.** Cada linha são 200 partidas: 100 começos, cada um jogado dos dois lados.

| Quem | Contra | Vence | Margem de erro (95 %) | IDS médio |
|---|---|:-:|:-:|:-:|
| Minimax | Aleatório | **100 %** | 98,1 a 100 | 91,9 contra 21,1 |
| Minimax | Reactivo | **93 %** | 88,6 a 95,8 | 93,5 contra 89,6 |
| Minimax | Utilidade | **64 %** | 57,1 a 70,3 | 93,5 contra 92,7 |
| Utilidade | Reactivo | **89,5 %** | 84,5 a 93,0 | 92,6 contra 89,7 |

**Como ler.** Cada ideia nova ganha à anterior. Contra o Utilidade a diferença no IDS é pequena (0,8 pontos): os dois jogam bem, e olhar em frente só decide as partidas renhidas.

**O preço de responder a tempo.** Antes da correcção da secção 15.7, com um limite de 1500 estados o Minimax vencia o Utilidade em 78 %, e com 250 em 70 %. Mas com 1500 uma jogada chegou a demorar mais de 2 segundos. Ficou 250. Depois da correcção vence 64 %. As margens de erro dos dois resultados tocam-se, por isso a descida pode ser acaso.

**Cortes alfa-beta**, em 200 cidades. O valor da jogada foi igual nas 200.

| Jogadas à frente | Estados sem cortes | Com cortes | Poupa |
|:-:|:-:|:-:|:-:|
| 1 | 8 | 8 | 0 % |
| 2 | 78 | 35 | 55 % |
| 3 | 647 | 186 | 71 % |

**Jogo do galo**, desde o tabuleiro vazio: 43 347 estados com cortes, contra 1 290 105 sem. Nunca perde.

**Tempo por jogada ao vivo**, com a janela a desenhar, em 8 partidas: em média 0,3 a 0,5 segundos. A mais lenta demorou 1,4.

**Para repetir:** `python -m scripts.torneio minimax utilidade --sementes 100` e `python -m scripts.medir_minimax --cidades 200`.

**Pergunta provável.** *"Porque é que o Minimax só vence 64 % ao Utilidade?"* As cidades tocam-se pouco, por isso a melhor jogada para a minha cidade é quase sempre a melhor contra o adversário. O Minimax só ganha vantagem quando uma construção prepara outra.

---

## 13. Parte 8: classificador e adaptação

O jogo passa a observar-te. Um modelo diz qual é o teu estilo, o rival usa essa previsão, e o desafio e as missões ajustam-se a ti.

| Ficheiro | O que faz |
|---|---|
| `ecocity/agentes/estilos.py` | Jogadores simulados, cada um com um estilo conhecido |
| `ecocity/aprendizagem/historico.py` | Resume o que uma cidade fez, em 21 números |
| `ecocity/aprendizagem/dados.py` | Joga as partidas e guarda os exemplos |
| `ecocity/aprendizagem/treino.py` | Treina e compara os três modelos |
| `ecocity/aprendizagem/modelo.py` | Lê o modelo guardado, prevê e explica |
| `ecocity/aprendizagem/desafio.py` | O desafio, com histerese |
| `ecocity/aprendizagem/missoes.py` | Escolhe e verifica as missões |
| `ecocity/aprendizagem/perfil.py` | Guarda o teu progresso entre partidas |
| `ecocity/aprendizagem/estudo.py` | Partidas de pessoas, com carta secreta |
| `ecocity/aprendizagem/acompanhamento.py` | Junta a previsão, o desafio, as missões e o perfil durante a partida |
| `ecocity/interface/estilo.py` | O painel do F5 |
| `scripts/gerar_dados.py` | Cria `dados/estilos.csv` |
| `scripts/treinar.py` | Cria `modelos/estilo.json` e mostra os resultados |
| `scripts/medir_adaptacao.py` | Mede os níveis, a adaptação e a previsão |
| `scripts/avaliar_pessoas.py` | Testa o modelo com partidas de pessoas |

### 13.1 O que é um estilo ✅

| Estilo | Prefere construir | Costuma descurar |
|---|---|---|
| Industrialista | Indústria, comércio, central a gasóleo | Água, espaços verdes |
| Ecologista | Parque, parque solar, reciclagem | Água, habitação |
| Social | Escola, clínica, paragem | Energia, habitação |
| Equilibrado | O que fizer mais falta | Nada em especial |

Está em `ia.toml`, em `[estilos]`. O treino, o rival e as missões lêem a mesma tabela.

### 13.2 Quatro famílias de jogadores simulados, e uma só aparece no teste ✅

**O que é.** Um estilo pode jogar-se de várias maneiras. Fizemos quatro, com mecanismos diferentes:

| Família | Como decide | Onde entra |
|---|---|---|
| Gosto | Em parte das jogadas constrói algo de que gosta; nas outras segue o Willfredy | Treino e teste |
| Meta | Tem em mente uma cidade ideal e constrói o que mais falta para lá chegar | Treino e teste |
| Alarme | Acode ao indicador que vê pior, sem ouvir o Willfredy; a vontade de construir o que gosta compete com isso | Treino e teste |
| Objectivo | Experimenta as jogadas e fica com a que mais sobe aquilo que valoriza | **Só no teste** |

**Porquê.** Se o teste usasse os mesmos agentes do treino, o modelo podia aprender os tiques do programa e não o estilo. A família Objectivo nem sequer usa a lista de edifícios preferidos. É a prova mais difícil, e é a que conta.

**O ruído.** Cada jogador tem a sua intensidade e a sua percentagem de jogadas ao acaso, sorteadas. As pessoas também hesitam e mudam de ideias.

### 13.3 Vinte e um números por exemplo ✅

- **10 fracções das jogadas:** habitação, comércio, poluentes, energia limpa, água, verde, serviços, mobilidade, poupar e demolir.
- **3 fracções por gosto:** construções de economia, ambiente e pessoas que o Willfredy **não** pedia.
- **2 médias:** saldo e poluição emitida.
- **6 fracções dos turnos:** em quantos é que cada indicador foi o pior.

**Porquê fracções e não contagens.** Três parques em 5 jogadas dizem muito. Três em 15 dizem pouco. Com fracções, o mesmo modelo serve em qualquer turno.

**O que fica de fora.** O resultado, o IDS final e o vencedor. Só se sabem no fim, e o modelo tem de responder a meio. Usá-los era **fuga de informação**.

### 13.4 A partida inteira fica de um só lado ✅

**O que é.** 4128 partidas, cada uma com registos nos turnos 5, 10 e 15:

| Conjunto | Partidas | Família | Para que serve |
|---|:-:|---|---|
| Treino | 2736 | Gosto, Meta e Alarme | Ajustar os modelos |
| Validação | 456 | Gosto, Meta e Alarme | Escolher o modelo |
| Teste | 456 | Gosto, Meta e Alarme | Medir, uma vez, no fim |
| Teste novo | 480 | Objectivo | Medir com jogadores nunca vistos |

**Porquê por partida.** Os três registos de uma partida são parecidos. Com um no treino e outro no teste, o modelo reconhecia a partida.

### 13.5 Três modelos e uma regra para escolher ✅

**Mudou na Parte 13.** O modelo foi treinado outra vez e responde Equilibrado quando tem dúvida. O F1 com a família nova é agora 0,82. Ver a [secção 18.6](#186-um-classificador-que-sabe-dizer-não-sei-).

Árvore de decisão, regressão logística e MLP, contra uma referência que responde sempre o mesmo estilo.

**A regra, escrita antes de ver os resultados.** Conta o F1 macro na validação. Se um modelo mais simples ficar a menos de 0,02 do melhor, ganha o mais simples. A ordem é: árvore, regressão logística, MLP.

**Porquê F1 macro.** Dá o mesmo peso aos quatro estilos. Um modelo que falhe sempre um deles não se esconde atrás dos outros.

**O escalador** (média 0, desvio 1) ajusta-se só com o treino.

**O que medimos.** F1 macro no turno 10:

| Modelo | Validação | Famílias conhecidas | Família nova |
|---|:-:|:-:|:-:|
| Árvore de decisão | 0,72 | 0,74 | 0,77 |
| **Regressão logística (escolhida)** | 0,75 | 0,76 | **0,772** |
| MLP | 0,76 | 0,76 | 0,76 |
| Referência | 0,10 | 0,10 | 0,10 |

**A meta era 0,80 com a família nova e não foi atingida** (95 %: 0,734 a 0,807). O ponto fraco é o Equilibrado: só reconhece 47 em 120. Os outros três estilos são reconhecidos em 333 de 360. Quando o modelo tem mais de 90 % de certeza, acerta em 98 %.

**Porque é que o Equilibrado é difícil.** Não tem edifícios preferidos. Se a cidade precisar de vários parques, parece um Ecologista.

**A assumir na defesa.** Medimos o teste cinco vezes, sempre com partidas novas:

| Medição | O que mudou, a olhar só para treino e validação | F1 |
|:-:|---|:-:|
| 1 | – | 0,77 |
| 2 | Entradas "por gosto" | 0,798 |
| 3 | Adversário Reactivo e o dobro das partidas | 0,794 |
| 4 | Família Alarme no treino (**o modelo do jogo**) | 0,772 |
| 5 | Mais 4 entradas: insistência num gosto e variedade da cidade | 0,735 |

As diferenças são quase todas sorte das partidas. Nas da medição 5, o modelo da medição 4 faz 0,746: um empate. Pela regra do empate, ficou o mais simples, e as 4 entradas saíram.

**O número a dizer na defesa é "cerca de 0,76".** É a média das duas vezes em que o modelo do jogo foi medido em partidas nunca vistas (0,772 e 0,746).

**Porque não sobe mais.** Testámos 10 grupos de entradas, só com treino e validação. Nenhum subiu o F1 mais de 0,01. Um modelo muito mais potente (*boosting*), com 47 entradas, só chega a 0,78. O limite está nos jogadores: alguns têm um estilo fraco e jogam até 30 % das vezes ao acaso. Em 10 jogadas, isso não chega para os distinguir.

**Porque ficou a família Alarme, se não subiu o resultado.** A escolha faz-se com a validação, e aí há uma subida pequena (0,743 para 0,750). Sem ela no treino, o modelo só reconhecia esses jogadores com 0,62.

### 13.6 O modelo guarda-se em JSON ✅

**O que é.** O scikit-learn treina. O ficheiro guarda os números do modelo, e o jogo faz as contas da previsão com código nosso.

**Porquê.**
- O ficheiro abre-se e lê-se. Traz as métricas, a versão, a semente e a impressão digital dos dados.
- O jogo não precisa do scikit-learn: abre mais depressa e o executável fica mais leve.
- O formato habitual (*pickle*) pode correr código escondido e deixa de abrir com outra versão da biblioteca.

**Como sei que as contas estão certas?** Um teste compara as nossas probabilidades com as do scikit-learn, nos três modelos.

**Sem o ficheiro**, ou com um ficheiro estragado, o jogo continua: o rival não prevê o estilo e a missão aponta à área mais fraca.

### 13.7 O que o rival faz com a previsão ✅

**O que é.** Quando o Minimax imagina a **tua** jogada, só compara 8. Agora os edifícios do teu estilo provável vêm primeiro.

**Só com confiança.** Abaixo de 50 % de certeza, joga como antes. Se fores Equilibrado também: esse estilo não tem edifícios preferidos.

**Onde se vê.** No Raio-X, a coluna "Resposta esperada" passa a dizer, por exemplo, "Se és Industrialista (95 %)".

**Serve para alguma coisa?** Sim. Em 2476 construções de jogadores simulados, o rival tinha imaginado o edifício certo em **74 %** com a previsão e em **54 %** sem ela.

**A assumir.** Isto mede se o rival te percebe melhor, não se ganha mais. As cidades tocam-se pouco (secção 12.14), por isso não esperamos muitas vitórias a mais, e não as medimos.

### 13.8 O desafio D, com histerese ✅

**Mudou na Parte 13.** Contra o Minimax, `D` compara-te com o rival e não com a curva, e as folgas das forças são outras. Ver a [secção 18.5](#185-o-desafio-compara-te-com-o-rival-).

**O que é.** `D` vai de 0 a 1 e começa em 0,5. No fim de cada turno compara o teu IDS com uma curva de referência. Mais de 5 pontos acima, `D` sobe 0,05. Mais de 5 pontos abaixo, desce 0,05.

**A curva** é o IDS médio dos jogadores simulados em cada turno, em 2094 partidas que começam com o mapa vazio.

**O que corrigimos.** A primeira curva juntava também partidas que já começavam com edifícios. Pedia 20 pontos no turno 1, quando o normal é 13. Contra uma pessoa o mapa começa sempre vazio, por isso `D` descia sem razão.

**Três forças do rival, com dois limites entre cada par:**

| Passagem | Sobe quando D chega a | Desce quando D cai abaixo de |
|---|:-:|:-:|
| Calmo ↔ Normal | 0,40 | 0,25 |
| Normal ↔ Forte | 0,70 | 0,55 |

**Exemplo.** Com D = 0,70 o rival passa a Forte. Se D voltar a 0,65, continua Forte. Só volta a Normal abaixo de 0,55. Com um só limite, saltava de força em quase todos os turnos.

**O que muda em cada força.** A profundidade e a **folga**. A folga é quantos pontos o rival aceita perder: sorteia uma das jogadas que ficam a essa distância da melhor.

| Força | Jogadas à frente | Folga | Vence o Reactivo | Vence o Utilidade |
|---|:-:|:-:|:-:|:-:|
| Calmo | 2 | 10 | 25 % | 10 % |
| Normal | 2 | 3 | 50 % | 0 % |
| Forte | 3 | 0 | 90 % | 60 % |

São 20 partidas por casa da tabela. Chega para ver os degraus, não para dizer a percentagem exacta. Contra o Utilidade, o Calmo venceu 2 partidas e o Normal nenhuma, mas é acaso: em média o Calmo perde por 12,4 pontos de IDS e o Normal por 5,4.

**Porquê a folga, e não só a profundidade.** Com 2 ou 3 jogadas à frente e sem folga, o rival joga quase igual. A folga é que cria a diferença. E os erros são plausíveis: nunca escolhe uma jogada que, pelas contas dele, perca mais do que a folga.

**A folga e os cortes.** Um corte só prova o **máximo** que uma jogada vale. Para sortear é preciso o valor exacto. Por isso, com folga, o Minimax só corta o que fica abaixo da melhor jogada menos a folga.

**Só o Minimax tem forças.** Contra os outros agentes, `D` serve só para as missões. Na demonstração não há adaptação, para se poder repetir.

**Pergunta provável.** *"Isto é aprendizagem?"* Não. É uma regra com dois limites. A aprendizagem está no classificador.

### 13.9 Missões ✅

**O que é.** A partir do turno 6 recebes uma missão com 5 turnos de prazo: subir uma das áreas que o teu estilo descura. Escolhe-se a que está mais baixa. Sem certeza sobre o estilo, é a área mais fraca da cidade.

**O alvo.** Pede de 10 pontos (D = 0) a 30 pontos (D = 1), e nunca passa de 95. Com a água a 30 e D = 0,5, o alvo é 50.

**Onde se vê.** No painel dos indicadores, junto à área, com um traço no alvo. O F5 diz porque foi escolhida.

**O prémio é uma estrela**, guardada no teu perfil. Não dá moedas: a partida contra o rival tem de ser justa, e subir a área fraca já faz subir o IDS.

**O perfil** guarda em `perfis/jogador.json` o `D`, as estrelas, as partidas e as vitórias. Desde a Parte 10 guarda também os níveis passados, o último estilo e se o som está ligado. Não tem nome nem data. A partida seguinte começa com o `D` da anterior. Se o ficheiro se estragar, começa de novo.

### 13.10 Partidas de pessoas, com carta secreta ✅

**O que é.** No início, "Ajudar o estudo". Quem aceita recebe uma carta com um estilo e joga assim. A carta é a etiqueta verdadeira. Sai um dos estilos com menos partidas, para ficarem equilibrados.

**Nestas partidas a IA não se adapta.** Sem missões, sem previsão e sem desafio. Uma missão empurrava a pessoa para fora do estilo da carta e estragava a etiqueta. O rival é o Reactivo, o mesmo do treino.

**Consentimento.** Antes de jogar, uma janela diz o que se guarda: a carta, as jogadas e os 21 números. Não se guarda nome, data, nem nada que identifique a pessoa. O nome do ficheiro é sorteado. Quem sai a meio não deixa nada guardado. Fica tudo no computador, na pasta `partidas/`, que não vai para o Git.

**Porque se guardam as jogadas.** Chegam para refazer a partida. Se um dia mudarmos os 21 números, as partidas de pessoas continuam a servir. Um teste confirma-o.

**Os resultados com pessoas aparecem à parte**, com `python -m scripts.avaliar_pessoas`, e não entram no treino. **Ainda não há nenhuma partida de pessoas.** É o que falta para saber se o modelo funciona fora da simulação.

### 13.11 O que medimos ✅

**Mudou na Parte 13.** Estes números são da economia antiga. Os actuais estão na secção 16.12.

**O jogo reage ao jogador?** 20 partidas por linha contra o Minimax, com o mapa vazio no começo:

| Jogador simulado | D no fim | Força no fim | Margem sem adaptação | Com adaptação |
|---|:-:|---|:-:|:-:|
| Fraco: 70 % das jogadas ao acaso | 0,14 | Calmo em 16 de 20 | −50,7 | −43,8 |
| Médio: 20 % ao acaso | 0,47 | Dividido | −35,3 | −29,9 |
| Forte: procura o maior IDS | 0,97 | Forte em 20 de 20 | −14,6 | −17,0 |

**Como ler.** A margem é o IDS do jogador menos o do rival. O desafio distingue bem os três jogadores. A adaptação aproxima o fraco e o médio do rival, e não facilita a vida ao forte.

**A assumir na defesa.** Aproximar não é ganhar: o fraco e o médio continuam a perder as 20 partidas, mesmo com o rival no Calmo. Quem começa pode escolher o Aleatório ou o Reactivo. Os níveis da Parte 10 dão ao rival uma folga maior (secção 15.1).

**As missões** também mudam. O alvo médio foi 43 para o fraco e 82 para o forte. Os jogadores simulados não sabem que há missões e cumprem 26 % a 41 % delas por acaso. Não são impossíveis nem de graça.

**Medido outra vez na Parte 11, com 100 partidas por linha:** os números finais estão na secção 16.12. A ajuda ao Médio é mais pequena do que aqui parece.

**Para repetir:** `python -m scripts.medir_adaptacao pessoa --sementes 20`. As outras partes são `forcas` e `previsao`.

### 13.12 Para mostrar na defesa ✅

1. Joga contra o Minimax e constrói indústria, comércio e central a gasóleo, sem esquecer as habitações.
2. Carrega em F5 depois do turno 5. Vês a certeza de cada estilo, o que mais pesou, o desafio e a missão.
3. Fecha o F5. No Raio-X, a coluna das respostas diz que estilo o rival esperava. O título diz com que força jogou.
4. Fecha o jogo e muda o nome de `modelos/estilo.json`. O jogo abre na mesma: o F5 diz que falta o modelo, e a missão aponta à área mais fraca.

---

## 14. Parte 9: Q-learning

O jogo ganha um quinto presidente. Ninguém lhe diz o que é bom: joga milhares de partidas sozinho e fica com uma tabela do que resultou.

| Ficheiro | O que faz |
|---|---|
| `ecocity/aprendizagem/situacao.py` | Resume a cidade numa de 216 situações |
| `ecocity/aprendizagem/qlearning.py` | O Q-learning. Não conhece o jogo |
| `ecocity/aprendizagem/ambiente.py` | Mostra o EcoCity ao treino, com a interface do Gymnasium |
| `ecocity/agentes/aprendiz.py` | O presidente que usa a tabela |
| `scripts/treinar_q.py` | Treina, mostra a curva e cria `modelos/q.json` |

### 14.1 A cidade resume-se em seis perguntas ✅

| Pergunta | Respostas |
|---|---|
| Quanto dinheiro tenho? | Menos de 100, menos de 200, ou mais |
| Falta energia? | Sim ou não |
| Falta água? | Sim ou não |
| Quanto polui a minha cidade? | Nada, menos de 6, ou mais |
| Faltam habitações? | Sim ou não |
| Em que fase vai a partida? | Começo, meio ou fim |

`3 × 2 × 2 × 3 × 2 × 3 = 216` situações.

**Porquê resumir.** Uma cidade tem um número enorme de estados. Quase nunca se repete um, e só se aprende com o que se repete.

**Porquê estes limites.** Com menos de 100 moedas não se paga quase nada. Com 200 paga-se tudo, incluindo a estrada. Uma indústria emite 6. Estão em `ia.toml`, em `[qlearning]`.

**Limitação.** Duas cidades diferentes podem cair na mesma situação. A tabela não vê, por exemplo, se já há escola. Isto causou o problema da secção 14.3.

### 14.2 Sete prioridades, e não 500 jogadas ✅

| Prioridade | Edifícios |
|---|---|
| Habitação | Habitação |
| Emprego | Comércio, indústria |
| Energia | Parque solar, central a gasóleo |
| Água | Estação de água |
| Mobilidade | Paragem |
| Verde | Parque, reciclagem |
| Serviços | Escola, clínica |

**Porquê.** 216 × 7 = 1512 notas. Com 500 jogadas eram mais de 100 mil, e quase todas ficavam por experimentar.

### 14.3 Só se escolhe entre as áreas em que falta algo ✅

**Mudou durante a parte.** Na primeira versão, o rival podia escolher sempre qualquer das sete áreas. Construía paragens umas atrás das outras: em "tudo bem, a meio da partida", a melhor nota era a da mobilidade, e a situação não diz que já há paragens.

**O que é.** Primeiro fala a lógica: em que áreas pede algum edifício? A tabela só escolhe entre essas. Se a lógica não pedir nada, pode escolher todas.

**Da prioridade ao edifício:**

1. A **lógica** diz as áreas em que falta algo.
2. A **tabela** escolhe uma. Por exemplo, energia.
3. A **lógica** diz o edifício dentro da área: primeiro o que o Willfredy pede, nunca o que ele manda evitar.
4. As **regras do CSP** e os pontos de cada casa dizem onde. Também não se tranca (secção 12.8).
5. O **A\*** faz a estrada.

**Se não puder pagar nada dessa área, poupa.**

**Limitação.** No fim da partida, quando a lógica já não pede nada, ainda repete paragens. Vê-se na semente 7, a partir do turno 15. Nessa altura sobra dinheiro, e acaba com um IDS de 94.

**Pergunta provável.** *"Então quem joga é a lógica?"* A lógica diz o que falta. Não diz o que vem primeiro. É isso que a tabela aprende, e é o que separa o rival treinado do rival sem treino: os dois têm a mesma lógica.

### 14.4 A recompensa ✅

```text
recompensa = (vantagem depois do turno) − (vantagem antes do turno)
vantagem   = IDS do rival − IDS do adversário
```

**Exemplo.** Estava 5 pontos à frente e passou a estar 8. A recompensa é **+3**.

**O castigo.** Se for à falência ou se o rio morrer, perde mais 100 pontos.

**Porquê a variação e não só a vitória no fim.** Uma vitória só se sabe passados 20 turnos. Era difícil descobrir que jogada a deu.

### 14.5 Como treina ✅

- **Adversário:** o Reactivo. Joga razoavelmente e é rápido.
- **Começos:** metade com o mapa vazio, como contra uma pessoa, e metade com o começo sorteado do torneio. Joga nas duas cidades.
- **Exploração:** com probabilidade ε, escolhe uma área ao acaso. ε começa em 1 e desce até 0,5 a meio do treino. No jogo é zero.
- **Taxa de aprendizagem:** α começa em 1 e desce com as visitas (1, 1/2, 1/3…), até 0,02. As primeiras notas são a média do que aconteceu, e uma partida estranha já não estraga uma nota com mil visitas.
- **2400 partidas, em rondas de 60:** as partidas de uma ronda jogam-se ao mesmo tempo, com a mesma tabela. No fim da ronda, a tabela aprende com todas, sempre pela mesma ordem. O resultado não depende do número de processos.
- **Do fim para o princípio:** cada partida estuda-se a começar pela última jogada. Assim, o que aconteceu no fim chega ao começo numa só partida.
- **Sementes próprias:** as do treino não aparecem na avaliação nem no torneio. Um teste confirma-o.

**Porque é que ε não desce até quase zero.** Experimentámos com 0,1. Em 50 começos sorteados vencia 33 vezes o Reactivo, e com 0,5 vencia 46. Uma situação junta várias cidades, e a nota é a média delas. Quando o rival deixa de explorar, passa a ver outras cidades, a média muda e as notas andam às voltas. Com ε alto, a mistura é estável. Como o Q-learning é *off-policy*, aprende a melhor escolha mesmo a explorar metade das vezes.

**Pergunta provável.** *"Isto ainda é Q-learning?"* Sim. A fórmula é a mesma. O Q-learning pode aprender com jogadas feitas antes, por outra versão da tabela. Chama-se aprendizagem *off-policy*.

### 14.6 A curva mede-se sem exploração ✅

**O que é.** De tantas em tantas partidas, o treino pára. O rival joga partidas de avaliação com ε = 0, sempre as mesmas.

**Porquê.** Durante o treino, ε desce. As recompensas subiam só por haver menos jogadas ao acaso, mesmo sem aprender nada.

**Um erro que corrigimos.** No início, metade das partidas de avaliação começava com o mapa vazio. Sem exploração e contra o Reactivo, que não usa o acaso, eram sempre **a mesma partida**. Um só jogo valia metade da nota, e a curva dava saltos. Agora são 50 começos sorteados, cada um jogado dos dois lados, e um teste confirma que são todos diferentes.

### 14.7 O mesmo código resolve a grelha do professor ✅

**O que é.** Um teste usa `qlearning.py` na grelha 5 × 5 do mini tutorial, com os mesmos obstáculos, recompensas e parâmetros. Tem de chegar ao objectivo em 8 passos, o mínimo possível.

**Porquê.** Ali sabe-se a resposta certa. É a mesma ideia do jogo do galo no Minimax (secção 12.2).

### 14.8 Durante o jogo já não aprende ✅

**O que é.** A tabela fica em `modelos/q.json`. O jogo só a lê.

**Porquê.** A mesma semente tem de dar a mesma partida. E uma só partida tua quase não mudava notas feitas com milhares.

**Sem o ficheiro,** todas as notas valem zero. Em caso de empate, sorteia. Joga como antes do treino, e o Raio-X di-lo.

### 14.9 No Raio-X ✅

**Exemplo real.** Demonstração, cidade 1 Q-learning, cidade 2 Reactivo, **semente 7**, turno 6:

```text
Problema    Falta energia (produz 10, gasta 11)
            Regra R9: convém
Prioridade  Viu: começo da partida, muito dinheiro
            falta energia
Energia      9,5        Verde       nada em falta
Serviços     5,0        Habitação   nada em falta
Emprego      3,5        Água        nada em falta
Mobilidade   nada em falta
Situação 181 de 216. Treinou Energia 184 vezes aqui.
```

**Como ler.** A nota é a vantagem que o rival espera ganhar daqui para a frente, com o futuro a valer um pouco menos. Energia dá 9,5 e emprego 3,5, **por isso** constrói primeiro o parque solar.

**"Nada em falta"** é uma área em que a lógica não pediu nada. **"Por experimentar"** é uma escolha que o treino nunca fez nesta situação.

### 14.10 O que medimos ✅

**Mudou na Parte 13.** Estes números são da economia antiga. Com a nova, o treino leva-o de 28 % para 61 % de vitórias contra o Reactivo, e passa por 192 das 216 situações (89 %). Os torneios novos estão na secção 16.11.

**A curva**, em 100 partidas contra o Reactivo, sem exploração:

![Curva de aprendizagem](figuras/e6_torneio_curva_q.png)

| Partidas de treino | Recompensa média | Vence |
|:-:|:-:|:-:|
| 0 | −10,1 ± 7,4 | 47 % |
| 240 | −11,2 ± 9,9 | 67 % |
| 720 | +3,6 ± 2,1 | 82 % |
| 1200 | +4,2 ± 2,1 | 82 % |
| 2400 | +3,6 ± 2,1 | 77 % |

Sobe até às 720 partidas e depois fica entre +2,5 e +4,2. As diferenças entre esses pontos cabem na margem de erro.

**Situações visitadas:** 156 das 216 (**72 %**). Das 60 que nunca viu, 36 são de cidades com pouco dinheiro. Quem segue a lógica raramente lá chega. Das 1512 notas, 572 foram experimentadas (38 %), porque a lógica só abre algumas áreas em cada situação.

**Torneios**, 200 partidas por linha, com sementes que o treino não viu:

| Quem | Contra | Vence | Margem de erro (95 %) | IDS médio |
|---|---|:-:|:-:|:-:|
| Q-learning | Q-learning sem treino | **72 %** | 65,4 a 77,8 | 90,6 contra 80,9 |
| Q-learning | Aleatório | **99 %** | 96,4 a 99,7 | 87,7 contra 19,4 |
| Q-learning | Reactivo | **73,5 %** | 67,0 a 79,1 | 91,0 contra 89,8 |
| Sem treino | Reactivo | 52 % | 45,1 a 58,8 | 83,0 contra 89,1 |
| Utilidade | Q-learning | **64,5 %** | 57,7 a 70,8 | 92,4 contra 91,1 |
| Minimax | Q-learning | **89 %** | 83,9 a 92,6 | 93,8 contra 91,3 |

**Como ler.** O treino levou-o de 52 % para 73,5 % contra o Reactivo. Fica atrás do Utilidade e do Minimax, que comparam jogadas na hora. Em troca, decide em 5 milésimos de segundo: o trabalho já foi feito no treino.

**A assumir na defesa.** 72 % passa a meta de 70 %, mas a margem de erro vai de 65 a 78. Parte da força do rival sem treino vem da lógica, que os dois usam.

**O futuro conta?** Uma experiência à parte: as mesmas 1800 partidas, com exploração total, e só γ diferente:

| γ | Recompensa | Vence ao Reactivo |
|:-:|:-:|:-:|
| 0 | +0,4 ± 2,9 | 74 % |
| 0,5 | +3,0 ± 2,2 | 81 % |
| 0,95 | +3,9 ± 2,1 | 87 % |

A tendência é clara nas vitórias. Nas recompensas, as margens de erro ainda se tocam.

**Para repetir:** `python -m scripts.treinar_q` treina outra vez e confirma que a tabela sai igual à guardada. Demora cerca de 2 minutos. `python -m scripts.torneio qlearning sem_treino --sementes 100` repete o torneio.

### 14.11 Para mostrar na defesa ✅

1. Corre `python -m scripts.treinar_q --partidas 600`. Demora menos de um minuto. A curva sobe à vista de todos. Este treino curto não substitui a tabela do jogo.
2. Abre `modelos/q.json`. Cada linha é uma situação, com sete notas e sete contagens.
3. Vê a demonstração Q-learning contra Reactivo e pára numa jogada. O Raio-X mostra as notas.
4. Muda o nome de `modelos/q.json` e repete. O Raio-X diz "sorteou a área".

**Pergunta provável.** *"Porque não aprende contra o Minimax?"* Uma decisão do Minimax demora cerca de 100 vezes mais do que uma do Reactivo. O treino passava de minutos a horas.

---

## 15. Parte 10: níveis, equilíbrio e acabamento

O sistema passa a ser um jogo: cinco níveis, um modo de equipa, eventos, som e partidas guardadas.

| Ficheiro | O que faz |
|---|---|
| `config/niveis.toml` | O que cada nível muda. Um nível novo não precisa de código |
| `ecocity/nucleo/niveis.py` | Lê os níveis e diz se se passou |
| `ecocity/nucleo/eventos.py` | Marca as secas, as avarias e as festas |
| `ecocity/csp/gerador.py` | Cria o mundo do nível 5 |
| `ecocity/interface/guia.py` | O tutorial do nível 1 |
| `ecocity/interface/guardada.py` | Guarda a partida a meio |
| `scripts/medir_niveis.py` | Mede a dificuldade |

**Nível e força são coisas diferentes.** O **nível** é a partida que se escolhe: Bairro Novo, Cacimbo… A **força** é o esforço do rival: Calmo, Normal ou Forte.

### 15.1 Cada nível ensina uma coisa ✅

| Nível | Turnos | Rival | Folga | Para passar | Ensina |
|---|:-:|---|:-:|---|---|
| 1. Bairro Novo | 10 | Aleatório | – | Habitação, energia e água a 60 | O que uma casa precisa |
| 2. Hora de Ponta | 15 | Utilidade | 18 | Transportes a 55 | Casas perto do emprego |
| 3. Rio Partilhado | 20 | Minimax, 1 jogada | 20 | Rio a 60 | O bem comum |
| 4. Cacimbo | 20 | Minimax, 1 jogada | 20 | Água e energia a 70 | Ter uma sobra |
| 5. Cidade Equilibrada | 20 | Minimax, ajusta-se | 7 a 14 | A pior área a 60 | Não abandonar nada |

**O que é passar.** É preciso **vencer e cumprir o objectivo**. Só vencer não chega: no nível 3 podia-se ganhar a poluir mais do que o outro.

**Porquê a folga.** Com 2 ou 3 jogadas à frente o Minimax joga quase igual (secção 13.8). A folga é o botão que muda mesmo a dificuldade.

**Todos os níveis estão abertos.** Quem passa um nível fica com um visto. Um jogo educativo não deve trancar a lição seguinte.

**O que mudou em relação ao plano.** O plano dava o Reactivo ao nível 1. Medimos: a pessoa simulada passava o nível 1 em 42 % das vezes e o nível 2 em 58 %. O primeiro nível era mais difícil do que o segundo. Agora o rival é o Aleatório.

**Pergunta provável.** *"Como sabem que a dificuldade sobe?"* O mesmo jogador simulado joga os cinco níveis. Segue os conselhos do Willfredy e engana-se em 5 % a 30 % das jogadas. Os resultados estão na secção 15.13.

### 15.2 Um nível só muda números ✅

**O que é.** Cada nível troca alguns valores de `jogo.toml`. No nível 2, um trajecto com custo 20 já vale zero; no jogo livre é 24. No nível 3, o rio começa a 55 e não recupera sozinho.

**Porquê.** As regras são as mesmas em todo o jogo. O que se aprende num nível serve no seguinte. E a IA não precisa de saber em que nível está: lê os números.

**Enganos no ficheiro** dão um erro que diz o nível e o campo.

### 15.3 Eventos: iguais para os dois, com um turno de aviso ✅

| Evento | Dura | O que faz |
|---|:-:|---|
| Seca | 3 turnos | As estações dão metade da água; o rio perde 3 pontos por turno |
| Avaria na rede | 2 turnos | Chega só 60 % da energia |
| Festa do bairro | 2 turnos | Cada parque e cada comércio rende 15 moedas por turno |

**Quando.** Só nos níveis 4 e 5, e nunca antes do turno 4. A semente decide a agenda. Nunca há dois ao mesmo tempo.

**Quantos.** O desafio `D` decide: no Cacimbo são 2 com D = 0 e 4 com D = 1.

**A IA não faz batota.** Quando o Minimax imagina o futuro, só vê os eventos já anunciados. Um teste esconde uma seca na agenda e confirma que a jogada não muda.

**O Willfredy também avisa.** Tem duas regras novas:

```text
R31:  Vem(seca) ∧ SemFolga(agua, d) → Recomenda(eta, d)
R32:  Vem(avaria) ∧ SemFolga(energia, d) → Recomenda(parque_solar, d)
```

**Exemplo.** A cidade produz 14 de água e gasta 9. Hoje chega. Com a seca produz 7, e já não chega. O Willfredy pede uma estação um turno antes.

**Pergunta provável.** *"O Minimax não devia ter nós de sorte?"* Um Expectimax pesava todas as secas possíveis. Aqui não faz falta: os dois sabem do evento um turno antes, e ele atinge os dois da mesma maneira.

### 15.4 O mundo do nível 5 é feito para ti ✅

**O que é.** Recebes uma cidade já começada, com os problemas que o teu estilo costuma deixar. O rival recebe a mesma, ao espelho.

| O teu estilo | O que herdas | O que falta |
|---|---|---|
| Industrialista | Casas, comércio e gasóleo | Água e ar limpo |
| Ecologista | Parques e energia solar | Casas, água e trabalho |
| Social | Escola, clínica e paragens | Energia, água e casas |
| Equilibrado | Um pouco de tudo | Tudo o resto |

**De onde vem o estilo.** Do classificador (secção 13). Guarda-se o último em que ele teve 50 % de certeza ou mais. Quem ainda não jogou recebe o mundo Equilibrado.

**Como se garante que tem solução.** Faz-se em duas provas:

1. **O CSP** coloca, num só plano, os 5 edifícios herdados e os 10 ou 11 que faltam. Se o plano existe, há espaço para tudo.
2. **Joga-se a solução** até ao fim, com as regras do jogo. Se o objectivo se cumpre, também chegam o dinheiro e os turnos.

Se uma das provas falha, sorteia-se outra vez. No mapa ficam só os herdados.

**Quantas tentativas.** Passam 6 a 16 em cada 100, conforme o estilo. Primeiro o limite era 60, e numa medição o jogo fechou-se: 3 % das partidas do mundo Equilibrado ficavam sem mundo. Agora o limite é 400. Criar um mundo demora 1 a 2 segundos, e o ecrã avisa.

**Porquê a segunda prova.** O CSP sabe de casas e distâncias, mas não sabe de turnos. Um mundo pode ter espaço para tudo e não haver tempo para o construir.

**Porquê sem AC-3.** Com 15 edifícios poupava 2 nós em 17, mas demorava 5 vezes mais.

**Um erro que os testes apanharam.** Um parque pode ficar na margem do outro lado. Quando se fazia o espelho, dois parques calhavam na mesma casa e um desaparecia. Agora esses planos são recusados.

**Pergunta provável.** *"A solução garante que ganho ao rival?"* Não. Garante que o objectivo é possível. Vencer depende de como jogas.

### 15.5 O desafio do nível 5 tem outra curva ✅

**O problema.** O desafio compara o teu IDS com o normal para o turno (secção 13.8). Essa curva começa em 13, porque o mapa começa vazio. No nível 5 já começas com perto de 50. O desafio subia sempre, sem razão.

**A solução.** O nível 5 tem a sua curva, medida em 96 partidas de jogadores simulados que começam nesse mundo. Vai de 52 a 70.

### 15.6 Salvar o Rio: a mesma pesquisa, outro objectivo ✅

**O que é.** Tu e a IA na mesma equipa. O rio começa a 30 e perde 1 ponto por turno. No fim, o rio e a cidade mais fraca têm de estar a 60. Ganham os dois, ou nenhum.

```text
Contra ti:  valor = IDS dele − IDS teu + 0,1 × rio
Contigo:    valor = IDS da cidade mais fraca + 0,1 × soma dos dois IDS + 0,5 × rio no fim
```

**O que muda no Minimax.** Na equipa, os dois lados escolhem o **máximo**. Ninguém escolhe o mínimo, por isso não há cortes alfa-beta. Com 2 jogadas à frente cabe no limite de nós.

**Um erro que corrigimos.** Primeiro contava o rio de hoje. O parceiro quase não cuidava dele: com um jogador forte, o rio acabava a 39. Um mangal dá 1 ponto por turno, e a 2 jogadas de distância isso não se vê. Agora conta o rio **no fim da partida, se nada mudar**. Com o mesmo jogador, o rio acaba a 91.

**Exemplo.** Rio a 40, faltam 10 turnos, um mangal e nenhuma poluição. Ganha 2 por turno: `40 + 10 × 2 = 60`.

**Pergunta provável.** *"Porquê a cidade mais fraca?"* Com a soma, o parceiro podia fazer uma cidade perfeita e deixar a tua cair. Assim, só ganha se a tua também estiver bem.

### 15.7 Um erro na avaliação do Minimax ✅

**Como apareceu.** Pusemos dois agentes de Utilidade iguais a jogar 200 partidas. Quem jogava primeiro venceu só 31 % das que tiveram vencedor. Devia ser perto de 50 %.

**A causa.** A cidade 1 imaginava a sua jogada e media a cidade **a meio do turno**. A cidade 2 joga em último, por isso media-a **depois de o dia passar**: com os impostos, os moradores novos e o rio. Os dois faziam contas em horas diferentes.

**A solução.** Mede-se sempre a cidade ao fim do dia. Se falta o outro jogar, imagina-se que ele poupa.

**O que isto muda.** Todas as tabelas com o Minimax e o Utilidade foram medidas outra vez.

**Pergunta provável.** *"Porque não viram isto antes?"* No torneio cada começo joga-se dos dois lados, e isso esconde a vantagem. Só se vê quando se separa quem joga primeiro.

### 15.8 O tutorial faz-se a jogar ✅

**O que é.** No nível 1 aparece um guia no lugar do Raio-X. Pede uma coisa de cada vez e realça o botão certo: uma habitação, energia, água, comércio e o Willfredy.

**Porquê.** Na Parte 2, uma pessoa fechou as instruções em 6 segundos e foi à falência sem construir uma casa. As pessoas não lêem antes; aprendem quando precisam.

**O guia vê a cidade, não conta cliques.** Um passo acaba quando a cidade já tem o que ele pede, feito por qualquer ordem. Pode fechar-se.

### 15.9 A partida guarda-se sozinha ✅

**O que é.** Depois de cada jogada, o jogo escreve `perfis/partida.json`. No início aparece **Continuar**.

**O que se guarda.** Só a receita: nível, semente, estilo, desafio do começo e a lista de jogadas. Para continuar, o jogo repete-as.

**Porquê a lista e não a cidade inteira.** A mesma semente e as mesmas jogadas dão sempre a mesma cidade. O ficheiro é pequeno, lê-se à vista e não se pode ter uma cidade impossível: uma jogada ilegal é recusada.

**Se o ficheiro estiver estragado,** ou se as regras mudaram, o jogo ignora-o e começa de novo.

**Não se guardam** as demonstrações, que se repetem com a semente, nem as partidas do estudo.

**Limitação.** O Raio-X não mostra as decisões anteriores à pausa. Só se guardou o que o rival fez, e não o que pensou.

### 15.10 Nunca só pela cor ✅

| Informação | Cor | E também |
|---|---|---|
| De quem é um edifício | Azul ou laranja | A bandeira: quadrada na cidade 1, triangular na 2 |
| Casa riscada pelo CSP | Uma por família | A letra da família |
| Objectivo cumprido | Verde | Um visto; por cumprir, um círculo vazio |
| Edifício que polui, no Willfredy | Vermelho | A letra P |

**Contraste.** Um teste calcula o contraste de cada letra com o fundo, pela fórmula da norma WCAG. O mínimo é 4,5.

### 15.11 Os sons são feitos por nós ✅

**O que é.** Um programa, `scripts/criar_sons.py`, faz oito sons curtos com ondas e ruído. As imagens, desde a Parte 12, são de outros: ver 17.3.

**Porquê.** Não há licenças de outros para cumprir nos sons. E qualquer pessoa os pode voltar a criar iguais.

**Cada som repete algo que já se vê.** Quem joga sem som não perde nada. Desliga-se na pausa, e fica assim.

O que não é nosso está em `CREDITOS.md`.

### 15.12 O executável ✅

**O que é.** `python -m scripts.criar_executavel` cria uma pasta `dist/EcoCity` com o jogo e o Python dentro. Abre num computador sem Python.

**Porquê uma pasta e não um só ficheiro.** Um ficheiro único descomprime-se em cada arranque e demora mais. Alguns antivírus também desconfiam dele.

**Continua a poder mudar-se um parâmetro.** A pasta `config` fica à vista, ao lado do programa.

### 15.13 O que medimos ✅

**Mudou na Parte 13.** Estes números são da economia antiga. As medidas actuais estão na [secção 18.11](#1811-a-dificuldade-dos-níveis-medida-outra-vez-).

**A dificuldade sobe?** O mesmo jogador simulado joga os cinco níveis. O Minimax, sem folga, prova que cada nível se pode ganhar.

| Nível | Pessoa simulada passa | Margem de erro (95 %) | Minimax passa |
|---|:-:|:-:|:-:|
| 1. Bairro Novo | **92 %** | 74 a 98 | 100 % |
| 2. Hora de Ponta | **79 %** | 60 a 91 | 100 % |
| 3. Rio Partilhado | **46 %** | 33 a 60 | 75 % |
| 4. Cacimbo | **42 %** | 29 a 56 | 96 % |
| 5. Cidade Equilibrada | **38 %** | 25 a 52 | 92 % |

São 24 partidas nos níveis 1 e 2, 48 nos outros, e 24 do Minimax em cada nível.

**A assumir na defesa.** A descida do nível 2 para o 3 é clara. Do 3 ao 5 as margens de erro tocam-se: a ordem é provável, e não está provada. E é um jogador simulado. Falta o teste com pessoas.

**Um acerto que a medição obrigou a fazer.** Com folga 7, o nível 4 passava-se em 25 % e o 5 em 33 %. O 4 era o mais difícil. Com folga 8 ficou no lugar.

**O parceiro ajuda?** Salvar o Rio, 24 partidas por linha:

| Contigo joga | Pessoa simulada salva o rio | Minimax salva o rio | Rio no fim |
|---|:-:|:-:|:-:|
| O nosso parceiro | **100 %** | 100 % | 86 e 91 |
| O Reactivo | 83 % | 100 % | 74 e 71 |
| O Aleatório | **0 %** | 0 % | 26 e 17 |

**Jogar primeiro dá vantagem?** 200 partidas de cada agente contra si próprio. Os empates não contam.

| Agente | Vence quem joga primeiro | Margem de erro (95 %) | Empates |
|---|:-:|:-:|:-:|
| Minimax | 80 de 155: **51,6 %** | 43,8 a 59,3 | 45 |
| Utilidade | 22 de 42: **52,4 %** | 37,7 a 66,6 | 158 |

A meta era ficar até 55 %, e os dois valores cumprem-na. Mas a margem de erro passa dos 55: não se prova que a vantagem não existe, só que é pequena.

**Algum edifício domina?** Não. A Habitação é o mais construído pelos vencedores, com 30 %. A meta era até 40 %. O contrário também se viu: nenhum vencedor constrói indústria, e a central a gasóleo e a reciclagem não chegam a 1 %. Quem joga bem não precisa de poluir. São úteis sobretudo para aprender com o erro.

**O que ficou por resolver.** No jogo livre, quem joga bem ainda acaba com cerca de 700 a 800 moedas por gastar. Mudar os preços obrigava a treinar outra vez os dois modelos. Preferimos dar o desafio com os níveis.

**Os pesos do IDS, 0,7 e 0,3,** ficaram iguais. Nenhuma destas medidas pedia para os mudar.

**Para repetir:** `python -m scripts.medir_niveis --sementes 48` e `python -m scripts.calibrar minimax`.

### 15.14 Para mostrar na defesa ✅

1. **Nível 3.** Constrói indústria e vê o rio descer. Abre o Willfredy: a R14 pede para evitar o que polui.
2. **Nível 4.** Espera por "No próximo turno: Seca". Abre o Willfredy e vê a R31.
3. **Nível 5.** Joga duas partidas com estilos diferentes e compara o mapa do começo.
4. **Salvar o Rio.** No Raio-X, a coluna diz "Equipa" em vez de "Valor". Joga sem plantar mangais: o parceiro planta-os por ti. Depois muda `peso_rio` de `[equipa]` para 0 em `ia.toml` e repete. Agora ninguém cuida do rio. Numa partida com o Utilidade no teu lugar, o rio acabou a 90 com o peso e a 20 sem ele.
5. Fecha o jogo a meio, abre outra vez e carrega em **Continuar**.

---

## 16. Parte 11: experiências

As afirmações do relatório passam a ter números, margens de erro e gráficos que qualquer pessoa pode repetir.

| Ficheiro | O que faz |
|---|---|
| `scripts/experiencias/__main__.py` | O comando único |
| `scripts/experiencias/comum.py` | Margens de erro, tabelas e estilo dos gráficos |
| `scripts/experiencias/e1_…` a `e7_…` | Uma experiência cada |
| `docs/resultados/dados/` | As medições em bruto, um CSV por experiência |
| `docs/resultados/RESULTADOS.md` | As tabelas, feitas pelo programa |
| `docs/figuras/` | Os gráficos |

### 16.1 Medir e desenhar são dois passos ✅

**O que é.** Primeiro medem-se os casos e guarda-se cada um numa linha de um CSV. Depois as tabelas e os gráficos fazem-se só a partir dos CSV.

**Porquê.** Medir demora minutos; desenhar demora segundos. Corrigir a legenda de um gráfico não obriga a jogar 2000 partidas outra vez. E quem duvidar de uma média pode abrir o CSV e refazer a conta.

**Exemplo.** `python -m scripts.experiencias` mede e desenha tudo. `python -m scripts.experiencias e1 e4` repete só duas. `python -m scripts.experiencias --desenhar` não mede nada.

**Pergunta provável.** *"Como sei que a tabela não foi escrita à mão?"* Apaga `RESULTADOS.md` e corre o comando com `--desenhar`. Sai igual.

### 16.2 Todos resolvem os mesmos problemas ✅

**O que é.** Em cada experiência, todos os concorrentes recebem as mesmas estradas, cidades, planos ou começos. A semente está escrita no código e aparece na tabela.

**Porquê.** Se cada um tivesse os seus casos, a diferença podia ser sorte. Com os mesmos casos, compara-se caso a caso.

### 16.3 Cada número leva a sua margem ✅

| O que se mede | Margem usada | Porquê |
|---|---|---|
| Média (nós, IDS, margem de pontos) | Intervalo a 95 %: média ± 1,96 × desvio ÷ √n | A média de muitos casos comporta-se bem |
| Percentagem (vitórias, acertos) | Intervalo de Wilson a 95 % | Continua certo perto de 0 % e de 100 % |
| F1 macro | *Bootstrap*: sorteiam-se os exemplos 1000 vezes e vê-se quanto o F1 muda | O F1 não tem uma fórmula simples para a margem |
| Tempo | Mediana e percentil 90 | Uma pausa do Windows estraga uma média, mas não uma mediana |

**Exemplo.** 128 vitórias em 200 são 64 %. O intervalo de Wilson vai de 57 a 70 %. Como 50 % fica de fora, a vantagem não é sorte.

### 16.4 Os nós contam mais do que o tempo ✅

**O que é.** O trabalho de uma pesquisa mede-se em nós. O tempo aparece ao lado, só como informação.

**Porquê.** Os nós são sempre iguais, em qualquer computador. O tempo muda com o computador e com o que ele estiver a fazer.

### 16.5 Os resultados maus também entram ✅

**O que é.** Cada experiência tem uma parte "O que não correu bem".

**Porquê.** Um relatório em que tudo resulta não convence. Assumir o limite antes de perguntarem mostra que se percebe o método.

### 16.6 E1: que algoritmo de caminho é melhor? ✅

![E1](figuras/e1_caminhos.png)

**Resposta: o A\*.** Em 1000 estradas, o UCS e o A\* dão sempre o menor custo. O A\* abre 16,2 nós (± 0,9) e o UCS 31,8 (± 1,0). Em 98 % das estradas abre menos nós do que o UCS, e nunca abre mais.

**O que não correu bem.**

- A Gulosa é mais rápida: abre 8,6 nós. Quem só quisesse velocidade escolhia-a, mas pagava 42 % a mais.
- A vantagem do A\* não se sente a jogar. Todos demoram menos de 1 milésimo de segundo, porque o mapa é pequeno.

**Pergunta provável.** *"Porque é que a margem conta uma média por cidade?"* Dez estradas da mesma cidade parecem-se. Se as contássemos como dez provas separadas, a margem saía pequena demais.

### 16.7 E2: que efeito tem o peso `w`? ✅

![E2](figuras/e2_peso.png)

**Resposta: até 1, só poupa trabalho. Acima de 1, começa a custar qualidade.** De w = 0 para w = 1, os nós descem de 31,8 para 16,2 e o custo fica igual. Com w = 2 abre 12,7 nós e já falha o melhor caminho em 4 % das estradas. Com w = 5 falha em 41 %.

**O que não correu bem.** Com w = 1,5 o custo sobe só 0,1 %. Na prática serviria. Ficámos em 1 pela garantia de óptimo, não por uma diferença que se veja.

### 16.8 E3: quanto poupam os cortes alfa-beta? ✅

![E3](figuras/e3_cortes.png)

**Resposta: 59 % (± 3) dos estados a 3 jogadas, sem mudar a decisão.** O valor da jogada foi igual nas 200 cidades, nas três profundidades. Quanto mais fundo, mais se poupa: 0, 45 e 59 %. Quando há 8 jogadas para comparar, a poupança é de 68 %.

**O que não correu bem.**

- A média esconde casos maus. Em 33 das 200 cidades poupou-se menos de 40 %, e em 16 não se poupou nada. São cidades com pouco dinheiro, que só têm duas ou três jogadas possíveis. Sem alternativas, não há nada para cortar.
- Com a economia antiga poupava-se 71 %. O dinheiro contado deixa menos jogadas para comparar, e por isso menos para cortar.
- Em 11 % das cidades, 3 jogadas à frente pedem mais de 250 estados mesmo com cortes. É o limite do jogo. Aí o rival fica com a resposta de 2 jogadas.

### 16.9 E4: que técnica de CSP mais ajuda? ✅

![E4](figuras/e4_csp.png)

**Resposta: o MRV, e só quando não há solução.** Nos 90 planos impossíveis, o simples experimenta 2582 nós em média e desiste em 7. Com MRV bastam 22,1, e prova os 90.

**Porquê.** Em 59 dos 90, um dos edifícios não tem nenhuma casa possível logo no início. O MRV começa por esse edifício e pára ao fim de 0 nós. O simples só dá por isso depois de tentar tudo com os outros.

**O que não correu bem.**

- O AC-3 não ajuda. Com MRV e *forward checking* já ligados, os nós ficam iguais e o tempo sobe de 0,8 para 3,4 milésimos de segundo.
- Quando há solução, as ajudas que riscam casas saem caras: o simples demora 0,06 milésimos e o *forward checking* 0,72. Há muitas casas livres e quase tudo serve.
- Os conflitos mínimos resolveram os 110 planos possíveis, mas nunca provam que um é impossível.

**Pergunta provável.** *"Porque é que a margem do simples é tão grande (2582 ± 1235)?"* Metade dos planos resolve-se em menos de 100 nós, e sete chegam ao limite de 20 000. Esses sete fazem 60 % da média. Por isso a tabela traz também a mediana, 99.

### 16.10 E5: que modelo classifica melhor? ✅

![E5](figuras/e5_classificador.png)

**Resposta: a regressão logística e o MLP empatam, e os dois ganham à árvore.** No turno 10, com jogadores que o treino nunca viu, a regressão logística faz 0,82 (0,79 a 0,85). A diferença para o MLP é −0,001: não se prova que um seja melhor. Para a árvore é +0,163, e o intervalo não inclui o zero.

**Porque ficou a regressão logística, se há empate.** A regra foi escrita antes (secções 13.5 e 18.6): em caso de empate, fica o mais simples. O teste não serve para escolher.

**O que não correu bem.**

- **A meta de 0,80 foi atingida, mas por pouco.** O intervalo começa em 0,79: não se prova que o valor verdadeiro esteja acima dela.
- **O Equilibrado continua a ser o mais difícil:** 60 em 117. O modelo chama Ecologista a 27 e Social a 26.
- **Com as famílias conhecidas o resultado é pior:** 0,71. A Alarme é a que mais o confunde: 0,61, contra 0,70 na Gosto e 0,80 na Meta. Esses jogadores acodem a urgências, e aí o gosto vê-se menos.
- **Mais jogadas não ajudam com a família nova:** 0,81 no turno 5 e 0,82 no turno 15. Com as conhecidas ajudam: 0,60 e 0,71.
- Os jogadores são simulados. O intervalo diz como o modelo se sai com outros jogadores simulados, não com pessoas.

### 16.11 E6: que agente joga melhor? ✅

![E6](figuras/e6_torneio.png)

**Resposta: Minimax, Utilidade, Q-learning, Reactivo e Aleatório, por esta ordem.** São 2000 partidas, 200 por par. Cada agente vence todos os que estão abaixo dele, e nenhuma margem de erro toca nos 50 %.

| Agente | Vence, no total | Milésimos de segundo por jogada |
|---|:-:|:-:|
| Minimax | 87,1 % | 721 |
| Utilidade | 73,4 % | 52 |
| Q-learning | 48,8 % | 4 |
| Reactivo | 35,8 % | 5 |
| Aleatório | 2,2 % | não medido |

**O que mostra.** Pensar mais dá mais vitórias. O Q-learning é a excepção interessante: vence o Reactivo em 61 % e demora o mesmo que ele, porque já pensou durante o treino.

**A curva de aprendizagem** está na secção 14.10. Sai do mesmo comando.

**O que não correu bem.**

- **Vencer mais não é jogar muito melhor.** O Minimax vence o Utilidade em 71 %, por 3,8 pontos de IDS (± 1,7). Demora 14 vezes mais por jogada. Com a economia antiga a diferença era só de 0,8: com o dinheiro contado, olhar em frente vale mais.
- **O Reactivo e o Q-learning vão à falência** em cerca de 8 % dos começos. Pagam primeiro a água e a luz, e já não lhes chega para as casas.
- **O intervalo de Wilson é um pouco optimista.** As duas partidas do mesmo começo parecem-se. Contando uma média por começo, os 71 % têm ± 7,5, e não ± 6,2. A conclusão mantém-se: o limite de baixo é 63,5 %.
- **O Aleatório é um adversário fraco demais.** Vai à falência em mais de um quarto das partidas. Vencê-lo prova pouco.
- **Os tempos** foram medidos com dez processos ao mesmo tempo. No jogo, uma jogada do Minimax demora 0,3 a 0,5 segundos (secção 12.14).

**Pergunta provável.** *"Porque não fazer mais partidas, para ter menos margem?"* Para cortar a margem para metade é preciso o quádruplo das partidas. A ordem dos agentes já está decidida com 200.

### 16.12 E7: a adaptação ao jogador funciona? ✅

![E7](figuras/e7_adaptacao.png)

**Resposta: sim. Aproxima os três jogadores do rival, e mais quem joga pior.** São 600 partidas contra o Minimax, 100 por linha. A margem é o IDS do jogador menos o do rival.

| Jogador simulado | D no fim | Sem adaptação | Com adaptação | Diferença | Vence sem | Vence com |
|---|:-:|:-:|:-:|:-:|:-:|:-:|
| Fraco | 0,15 | −31,0 | −18,0 | **+13,0 ± 1,6** | 5 % | **23 %** |
| Médio | 0,31 | −18,7 | −8,6 | **+10,1 ± 2,1** | 14 % | **32 %** |
| Forte | 0,44 | −13,0 | −6,9 | **+6,1 ± 2,3** | 3 % | **31 %** |

**Como ler.** Nos três, a diferença passa a margem de erro. A ajuda é o dobro para o Fraco, que é quem mais precisa.

**Porque melhorou em relação à Parte 11.** Antes o Fraco perdia as 100 partidas. Mudaram duas coisas: o `D` compara-te com o rival, e o Calmo engana-se mais (secção 18.5).

**Porque se compara partida a partida.** É o mesmo jogador, com a mesma semente, nas duas. Ao subtrair cada par, a sorte comum desaparece e o efeito vê-se: o Fraco melhorou em 95 das 100 partidas.

**As missões** também acompanham o jogador. O alvo médio é 23 para o Fraco, 34 para o Médio e 43 para o Forte.

**O que não correu bem.**

- **O rival ainda ganha mais vezes.** Com adaptação, os três jogadores vencem entre 23 e 32 %. O equilíbrio seria perto de 50 %.
- **As missões cumprem-se pouco:** 18, 15 e 3 %. Os jogadores simulados não sabem que elas existem, mas o Forte devia cumprir mais por acaso. Podem ser difíceis demais para quem joga bem.
- **O desafio ainda se engana,** mas menos: em 10 das 100 partidas do Fraco o rival acaba na força máxima. Antes eram 14.
- São jogadores simulados. Se uma pessoa sente a diferença, só o teste com pessoas o diz.

### 16.13 Para mostrar na defesa ✅

1. Corre `python -m scripts.experiencias e1 e2 e4 --rapido`. Demora menos de um minuto e guarda à parte.
2. Abre `docs/resultados/RESULTADOS.md` e, ao lado, um CSV de `dados/`. Cada linha é um caso medido.
3. Muda `w` numa estrada (secção 8.5) e compara com o gráfico da E2.

**Para repetir tudo:** `python -m scripts.experiencias`. Demora cerca de uma hora: 30 minutos do torneio e 15 da adaptação. Os nós, os pontos e as vitórias saem iguais. Só os tempos mudam.

---

## 17. Parte 12: auditoria e mundo visual

Antes do relatório, o jogo inteiro foi revisto contra a grelha de avaliação. O que estava fraco era o aspecto, o espaço e alguma falta de fluidez.

| Ficheiro | O que faz |
|---|---|
| `ecocity/interface/camara.py` | Converte casas em pontos do ecrã e o contrário; desliza e aproxima. Não usa Pygame |
| `ecocity/interface/sprites.py` | Carrega as imagens e reduz cada uma ao tamanho pedido |
| `ecocity/interface/terreno.py` | Pinta o chão, o rio e a paisagem, aos bocados |
| `ecocity/interface/mapa.py` | Desenha a cidade por ordem de profundidade e os avisos por cima |
| `ecocity/interface/vida.py` | Fumo, pó, carros e barcos |
| `ecocity/interface/tinta.py` | Desenha os painéis nítidos em qualquer tamanho de ecrã |
| `ferramentas/sprites/` | A receita que transforma os modelos em imagens |

### 17.1 O que a auditoria encontrou ✅

| Critério da grelha | O que já estava bem | O que faltava |
|---|---|---|
| Criatividade e valor educativo | Rio partilhado, equipa, Willfredy | A cidade não parecia uma cidade: a causa e o efeito só se liam em números |
| Agentes | PEAS, fichas, torneio | As pessoas deslizavam como peças; não se via quem eram |
| Pesquisa | Cinco algoritmos medidos | Nada em falta |
| CSP | Medido e confrontado com o OR-Tools | Nada em falta |
| Lógica | Motor próprio, "Porquê?" | Nada em falta |
| Aprendizagem | Três modelos, Q-learning | F1 de 0,76, abaixo da meta: assumido (13.5) |
| Interface e funcionamento | Níveis, guia, guardar | Janela pequena, mapa preso, desenhos simples, solavancos enquanto o rival pensa |
| Testes e relatório | Testes e sete experiências | O relatório, na última parte |

**O que ficou por resolver, e porquê.** O F1 de 0,76 depende dos dados simulados: subi-lo à força seria ajustar o modelo ao teste. E falta o teste com pessoas, que só se faz com pessoas.

**Consequência.** Esta parte mexe na janela e na velocidade. As regras, os níveis e os modelos treinados ficam iguais. Se mudassem, as sete experiências da Parte 11 deixavam de valer.

### 17.2 Vista isométrica ✅

**O que é.** Cada casa do mapa é um losango duas vezes mais largo do que alto. Vêem-se duas paredes e o telhado de cada edifício.

**A conta.** Uma casa `(x, y)` fica em `((x − y) · L/2, (x + y) · L/4)`, em que `L` é a largura do losango. Exemplo com `L = 96`: a casa `(6, 5)` fica em `(48, 264)`.

**Porquê.** É a vista clássica dos jogos de cidades. Mostra volume sem precisar de 3D durante o jogo.

**Como se sabe onde se clicou.** Faz-se a conta ao contrário: do ponto do ecrã à casa. Um teste vai e volta em todas as casas e com as 11 aproximações.

**O que tapa o quê.** Desenha-se por ordem de `x + y`: primeiro o que está longe, no fim o que está perto.

**Limitação.** Um edifício alto tapa a casa de trás. Por isso, para ver ou demolir, também conta apontar ao telhado. Para construir, conta só o chão.

**Pergunta provável.** "Isto é 3D?" Não. São imagens planas, postas por ordem.

**O que não muda.** Por dentro, o mapa continua a ser uma grelha. O A\*, o CSP e o Minimax não sabem que a vista mudou.

### 17.3 Imagens prontas, de domínio público ✅

**O que é.** Os edifícios, as pessoas, os carros e as árvores vêm dos pacotes de Kenney, com licença CC0. São modelos 3D, fotografados uma vez, com a mesma câmara e a mesma luz. O jogo só usa as imagens.

**Porquê.** Tudo tem o mesmo estilo. Misturar imagens de autores diferentes dava uma manta de retalhos.

**O que é nosso.** A composição de cada lote, por exemplo a cruz da clínica, a bandeira da escola e o candongueiro azul e branco.

**Como se fez.** `ferramentas/sprites/` tem a receita: 96 imagens, cerca de 2 MB. Só serve para as refazer; o jogo não precisa dela. A origem de cada pacote está em `CREDITOS.md`.

**Segurança.** Dos ficheiros descarregados só se aproveitaram modelos, imagens e texto. Não se executou nada do que veio.

**Rejeitado.** Desenhar em 3D durante o jogo: exigia outra biblioteca e uma placa gráfica melhor.

### 17.4 Ecrã inteiro e câmara ✅

**O que é.** O jogo abre em ecrã inteiro e o mapa ocupa tudo. Os painéis ficam por cima e a tecla Tab esconde-os. Desliza-se com o rato, com W, A, S e D ou no mapa pequeno. A roda aproxima e afasta.

**Porquê.** A cidade deixa de estar presa a um rectângulo. Isto substitui a decisão 7.5.

**Arrastar ou clicar.** O clique no mapa só conta ao largar o botão, e só se o rato andou menos de 5 pontos. Assim, ninguém constrói sem querer ao deslizar.

**Letras nítidas.** Os painéis pensam numa janela de 1280 × 720, mas cada letra é desenhada já no tamanho final. Antes esticava-se a imagem toda.

**O chão pinta-se em quadrados** de 512 pontos, que ficam guardados. Ao construir, só se repintam os quadrados onde algo mudou.

### 17.5 Cidade grande, só no jogo livre ✅

**O que é.** No jogo livre escolhe-se o tamanho do mapa: **Normal**, 20 × 12, ou **Grande**, com 30 × 18 casas e 35 turnos. Cada cidade passa de 120 para 270 casas onde pode construir, já com a margem do rio.

**Porquê só aí.** Os níveis foram calibrados e as experiências medidas no mapa normal.

**O que isto prova.** Os agentes jogam no mapa grande sem se mudar uma linha deles. Contra a Utilidade, numa partida de teste, o Minimax acabou com IDS 95,3 contra 95,2.

**Limitação.** O Q-learning e o modelo do estilo treinaram no mapa normal. No grande jogam, mas não se mediu quão bem.

**Onde se muda.** `config/jogo.toml`, em `[tamanhos]`. Cada tamanho diz só o que é diferente.

### 17.6 As pessoas andam mesmo ✅

**O que é.** Cada perfil tem figuras próprias, com oito imagens de passada em quatro direcções. O caminho é o que o A\* escolheu, como antes.

**Pela berma.** Cada um anda pela sua direita, por isso quem vai e quem vem não se atravessam. Os carros fazem o mesmo na faixa.

**A passada depende da distância**, e não do tempo. Assim os pés não escorregam.

### 17.7 O que se vê diz a verdade ✅

**O que é.** O fumo sai só dos edifícios que poluem. O rio muda de cor com a saúde. Na seca, a erva seca. Uma cidade com menos de metade da energia escurece. Por cima das casas sem água ou sem luz aparece um balão com uma gota ou um raio. Num rio doente já não há barcos.

**Porquê.** Um efeito bonito que não quer dizer nada distrai. Num jogo educativo, a imagem também ensina.

**O que é só enfeite:** os carros, os barcos e as árvores fora dos distritos. Não entram nas contas, e um teste confirma-o.

**O ecrã inicial também é uma demonstração.** Por trás do menu, o Reactivo e o Q-learning constroem duas cidades a sério.

### 17.8 A rua tapada explica-se ✅

**O problema.** Se todas as casas à volta da tua rua tiverem edifícios, não sobra por onde a estrada sair. O jogo mostrava 745 moedas e o menu todo cinzento, sem dizer porquê.

**O que é.** Agora a mensagem diz o que se passa e que edifício vale a pena demolir. Escolhe o que abre mais casas; em caso de empate, um sem moradores e barato. E avisa antes, quando uma construção vai tapar a última saída.

**Como.** Percorre-se a rua e contam-se as casas livres a que ela chega. É a mesma função que o Minimax e a Utilidade já usavam para não se fecharem.

**Porque não se mudou a regra.** Proibir a jogada mudava as regras, e as experiências deixavam de valer.

**Quem cai nisto.** O Reactivo, sempre: em 8 partidas contra si próprio, ficou tapado no turno 10. É um bom exemplo do que falta a quem decide sem olhar para a frente. A Utilidade, o Q-learning e o Minimax nunca ficaram.

### 17.9 C++: medido e recusado ✅

**A pergunta.** A imagem aos solavancos enquanto o rival pensa. Reescrever uma parte em C++ resolvia?

**O que se mediu.** O Minimax demora cerca de 0,8 segundos por jogada. O tempo está espalhado por dezenas de funções pequenas; a mais cara leva 6 %. Não há um ponto único para acelerar.

**O problema verdadeiro.** Em Python só uma *thread* corre de cada vez. Enquanto o rival pensava, a imagem descia de 60 para 40 por segundo.

**A solução.** O rival pensa noutro **processo**, com o seu próprio Python. A janela fica com um núcleo só para ela. Enviar a cidade custa menos de 1 milésimo de segundo.

**Rejeitado.** C++: obrigava a escrever as regras duas vezes, e as duas versões podiam discordar. Também tornava a IA mais difícil de explicar. E não resolvia a espera: só a encurtava.

**Rejeitado também.** Trocar de *thread* mais vezes por segundo. Mediu-se: a decisão chegou a demorar 5 segundos.

**Se o outro processo falhar**, o rival volta a pensar dentro da janela. O jogo não pára.

### 17.10 O que medimos ✅

Num computador com ecrã de 1920 × 1080, numa cidade com 20 edifícios de cada lado:

| Medida | Rival noutra *thread* | Rival noutro processo |
|---|---|---|
| Imagens por segundo, enquanto ele pensa | 40 | 60 |
| Pior imagem enquanto ele pensa | 11,3 ms | 6,4 ms |
| Decisão do Minimax | igual | igual |

Desenhar uma imagem demora em média 5,1 ms. O limite para 60 por segundo são 16,7 ms. O desenho antigo demorava 2,5 ms, mas só em 1280 × 720.

Ao mudar de aproximação, o chão novo pinta-se de uma vez: 17 a 73 ms, uma só imagem.

**O que os testes apanharam.** A câmara ia atrás de cada jogada do rival e tirava a cidade de quem jogava do ecrã. Agora só segue uma decisão quando se está a rever.

**Limitação.** Sair do ecrã inteiro com F11 pára a imagem quase 2 segundos: é o tempo que o Windows leva a mudar.

---

## 18. Parte 13: jogo vivo

Esta parte melhora o que já existia em seis frentes: gráficos, movimento, regras, IA, menu e dificuldade. Ao contrário da Parte 12, **mexe nas regras**: por isso os modelos foram treinados outra vez e as experiências repetidas.

| Ficheiro | O que faz |
|---|---|
| `config/jogo.toml`, `[melhorias.*]` | O que cada edifício ganha quando é melhorado |
| `ecocity/nucleo/accoes.py` | A acção nova, `Melhorar(casa)` |
| `ecocity/interface/ambiente.py`, `tempo.py` | A hora do dia, a chuva, a neve, o pó, o apagão e as bandeirinhas |
| `ecocity/interface/calor.py`, `balanco.py` | Os mapas de calor e o efeito de cada jogada |
| `ecocity/interface/livre.py`, `opcoes.py`, `conselheiros.py`, `grafico.py` | O jogo livre, as opções, quem aconselha e o gráfico do fim |
| `ecocity/interface/fichas.py`, `mensagens.py`, `previsoes.py`, `nomes.py`, `abertos.py` | O que antes estava tudo em `sessao.py` |
| `ecocity/interface/vista.py`, `teclado.py`, `cliques.py`, `montra.py`, `janela.py` | O que antes estava tudo em `app.py` |

### 18.1 Dividir os ficheiros grandes ✅

**O que é.** `sessao.py` tinha 1101 linhas e `app.py` 738. Passaram a grupos de ficheiros, cada um com um só assunto.

**Porquê.** Na defesa pedem-te para abrir um módulo. Um ficheiro com um assunto explica-se em dois minutos.

**Como se fez sem risco.** Primeiro só se mudou o código de sítio, e os 1056 testes passaram sem mudar o que verificam. As regras novas vieram depois, noutro commit.

### 18.2 Melhorar um edifício ✅

**O que é.** Uma acção nova: `Melhorar(casa)`. Custa moedas e uma jogada, mas não gasta terreno nem estrada. Cada edifício melhora uma vez, e muda de imagem.

**Porquê.** As partidas acabavam com 700 a 800 moedas por gastar, e nenhum vencedor construía indústria. Uma melhoria dá um uso ao dinheiro.

**Exemplo.** Uma indústria polui 6. Melhorada, passa a Fábrica limpa e polui 1. A habitação passa a Prédio e leva 7 pessoas em vez de 4 no mesmo sítio.

**Alcance.** A escola, a clínica, a paragem e o parque melhorados servem casas mais longe.

**Resultado.** Quem vence faz cerca de 14 construções e 4 melhorias. Quase todas são Prédios.

**Rejeitado.** Três ou quatro níveis por edifício: mais números para decorar, sem outra ideia nova.

**Pergunta provável.** "Porque não é só um edifício novo?" Porque não ocupa terreno. Num distrito cheio, é a única forma de crescer.

### 18.3 Economia mais apertada e indústria com rendimento ✅

**O que é.** O dinheiro passou a contar:

| Valor | Antes | Agora |
|---|:-:|:-:|
| Moedas no começo | 600 | 350 |
| Imposto por morador | 3 | 2 |
| Imposto por empregado | 10 | 4 |
| Procura de casas por turno | +1 | +1,3 |
| Rendimento da indústria | 0 | 70 por turno |
| Rendimento da reciclagem | 0 | 15 por turno |

**Porquê.** A indústria poluía 6 e só dava empregos, que o comércio também dá. Agora há uma escolha com dois lados: dinheiro cedo contra ar e rio. Isso só é escolha se o dinheiro faltar.

**Critério, escrito antes de medir.** Nenhum edifício abaixo de 2 % das construções dos vencedores, e indústria em pelo menos um quarto das cidades que vencem.

**O que medimos.** Cada agente contra si próprio, em 60 partidas.

| Medida | Minimax | Utilidade | Meta |
|---|:-:|:-:|:-:|
| Cidades vencedoras com indústria | **20 %** | 10 % | 25 % |
| Indústria, nas construções | 1,7 % | 0,7 % | 2 % |
| Central a gasóleo | 1,4 % | 1,5 % | 2 % |
| Centro de reciclagem | 0,0 % | 1,5 % | 2 % |
| Moedas por gastar no fim | 522 | 502 | – |

**A meta não se cumpriu, mas melhorou muito.** Antes, nenhum vencedor construía indústria. Agora o Minimax constrói-a numa em cada cinco cidades. A central a gasóleo e a reciclagem continuam raras: o parque solar dá energia sem poluir, e o parque limpa o ar por metade do preço da reciclagem. Ficaram assim: servem para comparar e aprender. Mudar mais os preços obrigava a treinar tudo outra vez.

**Um defeito que o torneio apanhou.** Em 13 de 200 partidas, o Utilidade acabou com IDS 0. A cidade começava sem casas, e a lógica pedia primeiro água e luz. Sem gente o IDS é sempre 0, por isso nenhuma jogada parecia melhor do que poupar, e poupava até ao fim. Agora, numa cidade sem casas, a habitação entra sempre nas jogadas que o Utilidade e o Minimax comparam. O Reactivo e o Q-learning seguem a lógica à letra e ainda podem falir nesses começos.

**O dinheiro por gastar** desceu de 700 a 800 para cerca de 500. Ainda sobra.

### 18.4 Chuva e neve ✅

**O que é.** Dois eventos novos. A chuva enche o rio e tapa o sol: os painéis dão 60 %. A neve gela parte da água, e os painéis dão 30 %.

**Porquê.** Até aqui o painel solar era sempre a melhor escolha. Agora depender só dele tem um risco, como na realidade.

**A neve em Luanda é fictícia.** Só sai no jogo livre, com o tempo "Variável", porque ensina a mesma coisa de forma mais forte. A chuva sai também no nível 5.

**Ligação à IA.** O campo `solar` multiplica só a energia renovável. O Willfredy percebe-o pelo aviso, e o rival também, um turno antes.

### 18.5 O desafio compara-te com o rival ✅

**O que é.** O desafio D sobe quando estás mais de 5 pontos à frente do rival e desce quando estás mais de 5 atrás. Antes comparava-te com uma curva média.

**Porquê.** Na experiência 7, 14 de 100 partidas de um jogador fraco acabaram com o rival na força máxima. A curva dizia "está acima da média" mesmo quando ele perdia.

**Quando ainda se usa a curva.** Contra rivais que não mudam de força, como o Aleatório. Ganhar a esse não prova nada.

**As forças também mudaram.** Com a economia nova, a folga de 10 já não chegava para o Calmo se enganar. Agora vê uma jogada à frente e aceita perder 30 pontos; o Normal vê duas e aceita 6. Os resultados estão na secção 16.12.

### 18.6 Um classificador que sabe dizer "não sei" ✅

**O que é.** O classificador reconhecia só 47 de 120 Equilibrados. Agora, se a certeza do melhor estilo for menor do que 45 %, responde Equilibrado.

**Porquê faz sentido.** Um Equilibrado é quem não mostra gosto por nada. Não ter a certeza de nenhum gosto é um sinal disso.

**Como se escolheu.** Os parâmetros escolhem-se a prever uma família de jogadores que ficou fora do treino. Assim, treina-se para aquilo que o teste mede: jogadores nunca vistos.

**O que se tentou e não ajudou.** Entradas novas sobre a ordem dos conselhos. Não subiram o resultado e saíram.

**A regra que se cumpriu.** Tudo se escolheu sem olhar para o teste. O teste tem sementes nunca usadas e viu-se uma só vez. O F1 no turno 10, com a família nova, passou de 0,77 para **0,82**: a meta de 0,80 foi atingida.

**A assumir na defesa.** Nas famílias conhecidas desceu de 0,76 para 0,71, e os Equilibrados reconhecidos na família nova são 60 em 117. As regras do jogo mudaram, por isso os dois resultados não são da mesma prova.

### 18.7 O rival a pensar na tua vez: medido e recusado ✅

**A ideia.** Enquanto escolhes, o rival estudava a cidade noutro processo. Nos programas de xadrez chama-se *pondering*.

**O que medimos.** 48 partidas entre o Minimax com e sem essa ajuda: 18 vitórias, 19 derrotas e 11 empates. IDS de 90,3 contra 90,1.

**Decisão.** Não ajudou, e o código saiu. O limite do Minimax não é o tempo: são as 8 jogadas que estuda em cada nível (secção 12.6). Estudar mais cedo as mesmas 8 dá a mesma resposta.

**Pergunta provável.** "Então porque falam disto?" Porque uma ideia medida e recusada também é um resultado.

### 18.8 Turnos, dificuldade, tempo e estrelas ✅

**No jogo livre escolhes:**

| Escolha | Opções |
|---|---|
| Turnos | 10, 20, 30 ou 40 |
| Dificuldade | Fácil, Normal, Difícil ou Adaptativa |
| Tempo | Sempre bom ou Variável, com um evento por cada 6 turnos |
| Cidade | Normal ou grande |

**Porquê 20 marcado.** É a duração dos níveis e a que foi medida. Dez turnos ensinam depressa; quarenta deixam ver as melhorias todas.

**A dificuldade é uma das três forças do rival** (secção 13.8). A Adaptativa segue o desafio D. Só há dificuldade contra o Minimax e o Utilidade: os outros não comparam jogadas.

**As estrelas.** Em cada nível ganhas até três: passar; passar com 10 pontos de folga em todas as metas; e passar sem abrir o conselheiro. Ficam guardadas, com o teu melhor IDS.

**Porquê.** Quem passava um nível não tinha razão para o repetir. A terceira estrela pede que uses o que aprendeste.

### 18.9 A cidade mostra como está ✅

**Casas vivas.** Uma casa satisfeita tem jardim e, à noite, janelas acesas. Uma casa insatisfeita fica às escuras e com ervas altas à porta. O número vem da utilidade de quem lá vive (secção 9.2).

**Dia e noite.** Dez turnos são um dia. À noite acendem-se janelas e candeeiros. É só para ver: não muda nenhuma conta.

**O tempo.** Chuva e neve caem. A seca levanta pó, a avaria apaga as luzes, e a festa traz bandeirinhas.

**Mapas de calor.** A tecla M, ou um clique no indicador, mostra o ar, a água ou os trajectos de cada casa, do vermelho ao verde. Os números são os mesmos dos indicadores, e um teste confirma-o.

**Movimento.** Cada jogada faz subir do edifício o que mudou, por exemplo "+12 Água". As janelas aparecem em 0,26 segundos.

**Velocidade.** Entre 6 e 9 milésimos de segundo por imagem, em 1600 × 900. Para 60 por segundo há 16. Dar uma cor ao ecrã todo com `fill` custava 8 milésimos; colar uma imagem lisa faz o mesmo em 0,4.

**Pergunta provável.** "Isto não é só decoração?" Não. A causa e o efeito lêem-se no mapa: vê-se que casa está mal, e o mapa de calor diz porquê.

### 18.10 Opções e fim de partida ✅

**Opções.** Quem aconselha, volume, velocidade da IA, letra maior e menos movimento. Ficam guardadas.

**Dois conselheiros.** O Willfredy ou a Estefânia. Muda o nome e a imagem. As regras e as respostas são as mesmas: é a mesma lógica (secção 11).

**Menos movimento.** Para quem enjoa ou se distrai: sem textos a subir, sem chuva a cair e sem passagens entre janelas. O aviso do evento continua escrito.

**Fim de partida.** Um gráfico mostra o IDS das duas cidades em cada turno e a jogada tua que mais pesou.

**Letra.** O jogo leva a Fredoka, com licença livre. Assim vê-se igual em todos os computadores.

### 18.11 A dificuldade dos níveis, medida outra vez ✅

A economia nova desequilibrou os níveis: a pessoa simulada nunca passava a Hora de Ponta nem o Salvar o Rio. Mudaram-se o dinheiro do começo, a folga do rival e duas metas.

| Nível | Pessoa simulada passa | Margem de erro (95 %) | Minimax passa |
|---|:-:|:-:|:-:|
| 1. Bairro Novo | **88 %** | 69 a 96 | 100 % |
| 2. Hora de Ponta | **42 %** | 24 a 61 | 0 % |
| 3. Rio Partilhado | **46 %** | 28 a 65 | 58 % |
| 4. Cacimbo | **50 %** | 31 a 69 | 100 % |
| 5. Cidade Equilibrada | **54 %** | 35 a 72 | 92 % |
| Salvar o Rio | **62 %** | 43 a 79 | 100 % |

São 24 partidas da pessoa simulada e 12 do Minimax em cada nível.

**O 0 % do Minimax não é erro.** Vence sempre a Hora de Ponta, mas só procura IDS e não sabe da meta dos transportes. A pessoa simulada segue o conselheiro e cumpre-a em 58 % das vezes.

**A assumir na defesa.** O nível 1 é o mais fácil. Do 2 ao 5 as margens tocam-se: a medida não prova que a dificuldade sobe. O que cresce é o que se ensina.

**Salvar o Rio já não se ganha sempre.** Com o nosso parceiro passa em 62 %, e com o Aleatório nunca. Antes era 100 %. Mas o Reactivo no lugar do parceiro dá 79 %, com margens que se tocam: não se prova que o parceiro seja melhor do que ele.

### 18.12 Para mostrar na defesa ✅

1. No jogo livre, escolhe tempo "Variável". Mostra a chuva e a noite.
2. Constrói uma indústria longe das casas. Vê o texto a subir, e abre o mapa do ar com M.
3. Melhora essa indústria e abre outra vez o mapa: o vermelho desaparece.
4. Acaba uma partida de 10 turnos e lê no gráfico a jogada que mais pesou.

---

## 19. Resumo para rever antes da defesa

| Técnica | Responde a | Porquê esta | Limitação a assumir |
|---|---|---|---|
| Utilidade | Para onde vou? Vale a pena viver aqui? | Junta desejos em conflito | Os pesos são escolhidos por nós |
| A\* | Por onde passa a estrada? | Óptimo e orientado | Guarda muitos pontos em memória |
| Minimax | Que jogada resiste ao adversário? | Há dois lados opostos | Vê poucas jogadas à frente |
| CSP | Onde é permitido construir? | 85 milhões de hipóteses | Pode não haver solução |
| Lógica | O que está mal e porquê? | Explica-se, e acrescenta-se uma regra sem programar | Só sabe o que está nas regras |
| Classificador | Como joga esta pessoa? | O estilo não se vê directamente | Dados simulados; F1 de 0,82 com jogadores novos, mas 0,71 nas famílias conhecidas |
| Q-learning | Que prioridade rende no futuro? | O efeito chega tarde | A cidade é resumida em 216 situações; precisa da lógica para não se repetir |

**Se te bloquearem, volta sempre a isto:** qual é a pergunta, que técnica responde, porquê essa, e onde se vê no Raio-X.
