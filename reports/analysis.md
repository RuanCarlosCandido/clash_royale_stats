# Quanto vale gastar em um candidato?

**Proposta para o primeiro piloto** — reservar 60 partidas no total para cinco candidatos. Começar com três por candidato em ordem aleatória e distribuir as 45 restantes entre líder e desafiante, sem cortes definitivos. Se a finalidade for separar candidatos a poucos pontos percentuais de distância, aceitar que o resultado pode ser inconclusivo. Essa proposta orienta o desenho de um teste futuro. Nenhum deck real foi avaliado.

Não houve vencedor universal. No cenário moderado, a política adaptativa com 60 partidas encontrou o melhor em **46,02%** dos experimentos. Em **72,69%**, ficou a até 5 pontos percentuais (pp) dele. A diferença entre esses números é a razão para definir de antemão o que seria uma perda aceitável.

[Resultados por cenário e orçamento](simulation.md) · [Dados completos](simulation.json) · [Definições técnicas](../LAB.md)

## Como ler os números

Foram 10 mil replicações independentes por linha, semente 42, totalizando 4,2 milhões de experimentos. Das 420 linhas, 180 são da avaliação principal, 160 de sensibilidade e 80 de robustez. A soma dos tempos medidos por política foi de 51,8 segundos, sem a preparação compartilhada nem a gravação. Os tempos variam conforme o equipamento.

Cada partida resulta em vitória ou derrota. Cada candidato começa com Beta(1,1), sem histórico real. Depois de W vitórias e L derrotas, sua distribuição passa a Beta(1+W,1+L). O modelo supõe chances estáveis e independência condicional. Uma probabilidade posterior de 90% expressa o que o modelo atribui a uma hipótese, dados o prior e as partidas. Ela não garante 90% de acertos se repetirmos a regra de decisão.

A uniforme equilibra partidas. A redução sucessiva (halving) mantém aproximadamente metade do grupo a cada etapa. A adaptativa compara o líder pela média posterior com um desafiante escolhido por sorteios das distribuições dos rivais. A parada bayesiana testa se cada candidato supera um piso. Só essa última pode se abster. As duas políticas bayesianas são adaptações locais. Todas usam apenas resultados observados para decidir.

Acerto significa escolher qualquer candidato com a maior chance verdadeira. Proximidade aceita diferença até a margem declarada. Ambas as taxas incluem abstenções no denominador. A perda simples é a diferença para o melhor em pp, calculada apenas quando houve decisão. A perda acumulada soma as diferenças ao longo das partidas, em vitórias esperadas. Ela é secundária porque o objetivo é a escolha final.

O erro padrão de Monte Carlo de uma taxa com 10 mil replicações é de no máximo cerca de 0,50 pp. As políticas compartilharam sorteios por turno. Para comparar com a uniforme, usamos o erro das diferenças pareadas. Os intervalos aproximados de 95% abaixo são pontuais, sem correção por comparações múltiplas. Eles medem a precisão da simulação sob as hipóteses escolhidas. Não medem a incerteza sobre o jogador real.

## 1. O que funciona com poucas partidas?

Com 20 partidas e cinco candidatos, a adaptativa acertou 47,85% contra 44,87% da uniforme quando as chances variavam de 30% a 70% em passos de 10 pp (S1). Com um candidato excepcional (S4), foram 43,95% contra 41,09%. Já com passos de 5 pp (S2), a vantagem foi de apenas 0,97 pp, com erro padrão de 0,49 pp. Nesse orçamento, quatro partidas por candidato são uma triagem simples quando a complexidade operacional importa.

### Cenário moderado S2, chances de 40%, 45%, 50%, 55% e 60%

| Total | Acerto uniforme | Acerto halving | Acerto adaptativa | Adaptativa até 5 pp | Perda simples adaptativa |
|---:|---:|---:|---:|---:|---:|
| 20 | 32,10% | 32,92% | 33,07% | 57,56% | 7,10 pp |
| 40 | 38,09% | 38,58% | 40,72% | 67,03% | 5,72 pp |
| 60 | 41,70% | 45,33% | 46,02% | 72,69% | 4,87 pp |
| 100 | 47,71% | 50,31% | 53,31% | 79,94% | 3,86 pp |
| 200 | 58,78% | 61,17% | 62,90% | 88,61% | 2,60 pp |

Em 60 partidas, o ganho da adaptativa sobre a uniforme foi de 4,32 pp, com intervalo aproximado de 3,05 a 5,59 pp. A perda simples caiu de 5,47 para 4,87 pp. A alocação média, na ordem crescente das chances, foi 8,45, 9,94, 11,62, 13,70 e 16,28. Foram 43,72 partidas fora do melhor contra 48 na uniforme. A perda acumulada caiu de 6,00 para 5,03 vitórias esperadas.

## 2. Quantas partidas iniciais?

A análise de sensibilidade usou dois conjuntos exclusivos, C1 (36%, 43%, 47%, 53%, 63%) e C2 (31%, 37%, 39%, 44%, 48%). Variamos um fator por vez, mantendo a referência fixa na avaliação principal.

Com 60 partidas em C1, começar a adaptativa com 1, 3 ou 6 por candidato produziu 59,83%, 60,41% e 59,12% de acerto. Em C2, foram 41,27%, 40,84% e 40,90%. **Três é um ponto de partida operacional**, sem evidência clara de um número ótimo. Em C1, trocar o prior da adaptativa por Beta(0,5; 0,5) ou Beta(5; 5) levou o acerto de 60,41% para 60,36% ou 59,06%.

## 3. Quando interromper?

Na referência, após pelo menos três partidas de um candidato, a regra elimina quando a probabilidade de ficar abaixo de 50% chega a 90%. Pode encerrar quando todos forem eliminados ou quando restar um com pelo menos 80% de probabilidade de superar 50%. No fim, o líder precisa passar pelo mesmo teste de promoção. São parâmetros experimentais.

Em S2 com 60 partidas, a regra consumiu 59,58 em média, parou antes do teto em 2,08% e se absteve em 25,84%. Acertou em 35,99% do total e em 48,53% das decisões emitidas. A perda de 4,51 pp entre decisões exclui os casos difíceis que ficaram sem resposta.

Em S6, todos ficaram abaixo do piso. Com 60 partidas, a regra gastou 56,26 e se absteve em 74,65%. Os outros 25,35% resultaram em indicações insatisfatórias. Com teto de 200, gastou 124,93 e ainda indicou um candidato em 22,65%. As políticas obrigadas a escolher indicaram candidatos insatisfatórios em 100% dos casos. A parada faz mais sentido quando rejeitar todo o conjunto é uma opção útil e o teto é alto.

Em C1 com 60 partidas, exigir 65%, 80% ou 95% para promover reduziu indicações abaixo do piso de 16,99% para 11,64% e 3,90%. As abstenções subiram de 8,02% para 25,53% e 63,30%. É preciso definir o custo de uma indicação ruim e de uma rodada sem decisão antes de escolher esse limite.

## 4. Qual o risco de abandonar um bom candidato?

Em S2 com 60 partidas, o halving eliminou o melhor antes da última observação em 36,49% das rodadas. A parada bayesiana fez isso em 10,75%. Em S7, com dois líderes separados por 1 pp, o risco de eliminar ao menos um candidato a até 3 pp do melhor foi 69,26% e 19,42%, respectivamente. Ainda pode sobrar outro excelente. Uniforme e adaptativa não excluem formalmente candidatos, embora a adaptativa possa reduzir muito a atenção a um deles.

Em C1, com 60 partidas, mudar o limiar de eliminação de 80% para 90% e 97,5% reduziu o descarte prematuro do melhor de 19,62% para 8,17% e 1,08%. O gasto médio subiu de 55,46 para 59,37 e 60,00. Com Beta(5; 5), a regra de referência descartou o melhor cedo em 1,65%, mas se absteve em 33,20%. Portanto, o prior merece mais cuidado quando há cortes irreversíveis.

## 5. Quando admitir que não conseguimos distinguir?

Em S3, com chances de 48% a 52% e 60 partidas, a adaptativa acertou exatamente em 25,67%. Aceitando 2, 3 ou 5 pp, as taxas foram 68,10%, 85,05% e 100%. A última margem inclui todo o grupo por construção. Até uma escolha aleatória uniforme ficaria dentro de 3 pp em 80%. Com 200 partidas o acerto exato ainda foi 28,36%.

Em S7, com 60 partidas, a adaptativa acertou em 40,43%, mas ficou a até 2 pp em 78,42%. Em S5, todos empataram e qualquer escolha acertou por definição. Se a ordem entre candidatos próximos for essencial, registre a dúvida e mantenha alternativas. Uma escolha forçada não comprova superioridade. A abstenção testada aqui diz respeito ao piso absoluto e não certifica equivalência entre dois candidatos.

## 6. Qual orçamento adotar?

Para cinco candidatos, 60 é um compromisso para triagem. Em S2, gastar mais 40 partidas elevou a proximidade de 5 pp de 72,69% para 79,94%. Dobrar de 100 para 200 trouxe mais 8,67 pp. Se o custo de uma escolha ruim justificar isso, planeje 100 desde o início. Cada teto foi testado em separado. Uma extensão decidida ao observar os dados exigiria avaliação própria.

Com 20 candidatos, três partidas por candidato consomem todas as 60. Uniforme e adaptativa acertaram 8,31%, enquanto o halving chegou a 10,55% e eliminou o melhor em 89,45%. Com 200, as taxas foram 12,61%, 16,28% e 17,01%. Convém limitar o número de concorrentes simultâneos. S8 também estreita os intervalos entre candidatos, portanto não isola o efeito da quantidade.

## 7. Quando a adaptação compensa?

Com 60 partidas, a vantagem em acerto da adaptativa sobre a uniforme foi 7,06 pp em S1, 5,95 pp em S4 e 4,32 pp em S2. Em S3 e S7, os ganhos de 0,85 e 0,98 pp têm intervalos aproximados de 95% que incluem zero. Em S7, o halving teve 78,81% de proximidade a 3 pp contra 78,42% da adaptativa. Não há razão para declarar uma vencedora com base nessa diferença.

### Robustez em separado

Acerto com 60 partidas, usando como alvo a média esperada do horizonte inteiro. Os quatro ambientes partem de S2 e alteram as probabilidades ao longo do tempo.

| Alteração | Uniforme | Halving | Adaptativa | Parada |
|---|---:|---:|---:|---:|
| Tendências que invertem a ordem inicial | 42,01% | 38,29% | 46,61% | 35,38% |
| Aprendizado mais rápido nos inicialmente fracos | 30,62% | 32,70% | 31,34% | 26,87% |
| Mistura de adversários variável | 56,30% | 57,85% | 61,70% | 54,34% |
| Oscilações por sessões de dez partidas | 41,83% | 44,52% | 45,21% | 33,77% |

Com inversão da ordem, o halving eliminou o melhor em 54,32% das rodadas. Com aprendizado, a vantagem da adaptativa sobre a uniforme foi pequena. As alterações também mudam a distância entre candidatos. Esses testes não estimam a frequência desses efeitos no jogo.

## Limites do piloto

A simulação não modela empates em partidas, mecanismos do jogo, fadiga individual, cartas, adversários reais ou mudanças específicas de temporada. Os cenários e o piso são hipotéticos. Não há medidas reais de custo por partida nem função de utilidade para valorar abstenções. As variações de sensibilidade não cobrem todas as interações. Uma próxima investigação deveria avaliar explicitamente uma regra para declarar que dois candidatos estão suficientemente próximos, antes de automatizar decisões sobre decks reais.
