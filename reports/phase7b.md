# Phase 7B — orçamento de busca e robustez estrutural

**Recomendo testar H e G primeiro.** Ambos reapareceram em sete de dez buscas locais. E e F são contrastes exploratórios. Em 900 mil avaliações, aumentar o orçamento ampliou a recuperação de soluções estruturais, mas a seleção automática continuou instável. Não há estimativa de desempenho competitivo.

## Como ler o experimento

Usei o [estudo da 7A](../experiments/minion-horde.json), Tower Princess, Horda evoluída obrigatória e reservada, média até 4 e até duas mudanças de nome ou forma em [P7](../experiments/P7.json) e [P8](../experiments/P8.json). A geração livre não tem deck de origem. Seeds 71, 1531, 9007, 37813 e 82003, com um gerador local por execução. A primeira reproduz a 7A. As estratégias compartilham a lista de seeds. As cinco trajetórias por célula são as unidades de comparação. Os quatro orçamentos são prefixos correlacionados. A busca aleatória faz mutações locais no refinamento, sem garantia de uniformidade.

O [instrumento](../experiments/phase7b.py) replica o laço da 7A com registro de índices, guardando apenas assinatura e eixos fora da fronteira. Usa proposta, legalidade, análise, resumo, inserção e seleção originais. A [agregação](../experiments/phase7b_analysis.py) confere tentativas, repetições, avaliações e toda a fronteira ordenada contra a implementação original em 300 para a seed 71 nos seis casos. O relógio inclui manutenção da fronteira e do beam, exclui carga, gravação, seleção posterior e agregação. Dez processos simultâneos em baixa prioridade. Tempos de parede dependem de contenção.

Para cada caso, reuni as fronteiras finais dos dez percursos e removi vetores dominados e empates exatos. Só há dominância com os mesmos eixos presentes. **Recuperação** mede a parcela dessa referência empírica encontrada pelo percurso. **Retenção** mede a parcela dos vetores da fronteira local que ficou na referência. A referência inclui a própria execução, favorece máscaras raras e não estima a fronteira global. Um ponto recuperado permanece recuperado em prefixos maiores por construção. O ganho por mil mede quantos vetores adicionais foram encontrados por mil avaliações adicionais, desde zero na primeira linha.

## Benchmarks

R indica aleatória e B indica beam. Médias de cinco seeds. U conta assinaturas com formas, N conjuntos de nomes. Δ é a média de cartas a trocar entre dois avaliados distintos, entre 0 e 7. F/V conta decks e vetores distintos na fronteira local. Rec mostra média e desvio padrão amostral em pontos percentuais. J é o Jaccard médio entre os dez pares de fronteiras por nomes. Rep mostra quantos conjuntos finalistas saíram em pelo menos duas seeds sobre o total distinto entre as cinco seleções de quatro.

| Caso | Orçamento | s | U | N | Δ | F/V | Rec % | Ret % | Ganho/mil | J % | Rep |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Livre R | 300 | 1.6 | 300 | 300 | 6.54 | 74/73 | 0.15 ± 0.33 | 0.52 | 1.33 | 0.00 | 0/20 |
| Livre R | 3000 | 17.8 | 3000 | 3000 | 6.54 | 195/190 | 0.37 ± 0.37 | 0.55 | 0.22 | 0.00 | 0/20 |
| Livre R | 10000 | 60.1 | 10000 | 10000 | 6.54 | 279/268 | 1.35 ± 0.86 | 1.37 | 0.37 | 0.00 | 0/20 |
| Livre R | 30000 | 170.6 | 30000 | 30000 | 6.54 | 350/329 | 4.87 ± 0.70 | 3.98 | 0.47 | 0.00 | 0/20 |
| Livre B | 300 | 1.9 | 300 | 295 | 4.86 | 61/54 | 0.00 ± 0.00 | 0.00 | 0.00 | 0.00 | 0/20 |
| Livre B | 3000 | 18.4 | 3000 | 2918 | 4.79 | 238/162 | 5.62 ± 2.43 | 9.37 | 5.56 | 0.07 | 0/20 |
| Livre B | 10000 | 64.2 | 10000 | 9319 | 5.04 | 405/215 | 19.25 ± 1.60 | 24.66 | 5.20 | 2.05 | 0/20 |
| Livre B | 30000 | 208.3 | 30000 | 28905 | 6.27 | 460/238 | 27.94 ± 1.75 | 31.81 | 1.16 | 2.49 | 0/20 |
| P7 R | 300 | 1.5 | 300 | 294 | 2.14 | 28/22 | 0.00 ± 0.00 | 0.00 | 0.00 | 9.10 | 2/18 |
| P7 R | 3000 | 15.7 | 3000 | 2797 | 2.92 | 73/60 | 6.44 ± 2.79 | 6.61 | 1.41 | 2.86 | 0/20 |
| P7 R | 10000 | 53.7 | 10000 | 9376 | 3.19 | 116/89 | 22.03 ± 3.60 | 14.83 | 1.31 | 2.70 | 2/18 |
| P7 R | 30000 | 164.8 | 30000 | 27801 | 3.27 | 153/86 | 53.22 ± 7.25 | 36.76 | 0.92 | 8.32 | 1/19 |
| P7 B | 300 | 1.8 | 300 | 298 | 2.72 | 39/32 | 5.42 ± 3.03 | 10.65 | 10.67 | 0.11 | 0/20 |
| P7 B | 3000 | 18.2 | 3000 | 2778 | 2.83 | 100/49 | 53.90 ± 6.27 | 65.36 | 10.59 | 29.01 | 3/17 |
| P7 B | 10000 | 70.4 | 10000 | 9343 | 3.19 | 125/62 | 64.41 ± 3.79 | 61.44 | 0.89 | 24.36 | 3/17 |
| P7 B | 30000 | 209.2 | 30000 | 27776 | 3.28 | 153/63 | 75.25 ± 6.84 | 71.26 | 0.32 | 28.66 | 3/17 |
| P8 R | 300 | 1.3 | 300 | 294 | 2.12 | 37/28 | 0.00 ± 0.00 | 0.00 | 0.00 | 8.00 | 4/16 |
| P8 R | 3000 | 13.3 | 3000 | 2800 | 2.93 | 111/85 | 12.46 ± 5.26 | 9.01 | 2.81 | 1.21 | 0/20 |
| P8 R | 10000 | 48.5 | 10000 | 9389 | 3.19 | 160/104 | 25.90 ± 4.69 | 15.41 | 1.17 | 2.74 | 2/18 |
| P8 R | 30000 | 148.3 | 30000 | 27832 | 3.28 | 236/97 | 49.84 ± 6.41 | 31.92 | 0.73 | 9.85 | 0/20 |
| P8 B | 300 | 1.4 | 300 | 297 | 2.66 | 36/31 | 6.56 ± 5.05 | 13.15 | 13.33 | 0.76 | 1/19 |
| P8 B | 3000 | 14.9 | 3000 | 2809 | 2.85 | 100/50 | 41.31 ± 8.39 | 50.10 | 7.85 | 22.90 | 3/15 |
| P8 B | 10000 | 61.7 | 10000 | 9398 | 3.20 | 153/69 | 57.70 ± 7.81 | 51.47 | 1.43 | 18.70 | 3/17 |
| P8 B | 30000 | 207.0 | 30000 | 27844 | 3.28 | 209/64 | 78.36 ± 6.07 | 75.92 | 0.63 | 25.61 | 3/17 |

## O que mudou com o orçamento

A referência tem 267 vetores em oito máscaras na geração livre, 59 em seis para P7 e 61 em oito para P8. Em 30 mil, beam recuperou em média 74,6, 44,4 e 47,8 vetores por execução, contra 13,0, 31,4 e 30,4 na aleatória. No livre, a aleatória produz até mais vetores locais distintos, mas só 3,98% permanecem na referência. A contagem bruta da fronteira engana.

**O retorno depende do espaço.** No beam livre, passar de 3 a 10 mil ainda rende 5,20 vetores por mil. De 10 a 30 mil rende 1,16. Em P7 e P8 o maior salto termina em 3 mil. A aleatória recupera terreno na última faixa, sobretudo em P7. O beam de P8 ainda ganha 20,66 pontos percentuais de recuperação entre 10 e 30 mil. Não há evidência de convergência completa.

### O que o seletor entrega

Médias dos quatro finalistas por execução, de 300 para 30 mil. Defesa é o mínimo entre as três funções. Pressão e bait excluem a Horda. As últimas quatro colunas são porcentagens das 20 escolhas em 30 mil. Sem O indica ausência de papel objetivo. Sem C indica combinado aéreo ausente. Crítico considera o ar após feitiço. Filtro é uma verificação posterior que exige cobertura 5, defesa ≥ 2, bait sem Horda, papel objetivo e ambos os cortes aéreos presentes com residual moderado ou baixo. Ele exclui deliberadamente casos como E para medir sensibilidade.

| Caso | Defesa | Pressão | Bait | Sem O % | Sem C % | Crítico % | Filtro % |
|---|---:|---:|---:|---:|---:|---:|---:|
| Livre R | 2.15→2.25 | 3.25→4.55 | 1.00→1.00 | 5.0 | 85.0 | 35.0 | 15.0 |
| Livre B | 2.40→3.05 | 5.15→5.55 | 1.10→1.35 | 5.0 | 60.0 | 45.0 | 35.0 |
| P7 R | 1.85→2.00 | 4.20→5.05 | 1.00→1.00 | 0.0 | 45.0 | 30.0 | 55.0 |
| P7 B | 2.00→2.00 | 4.85→5.20 | 1.00→1.00 | 0.0 | 40.0 | 20.0 | 60.0 |
| P8 R | 1.30→1.80 | 3.75→4.20 | 0.75→1.00 | 0.0 | 50.0 | 30.0 | 35.0 |
| P8 B | 1.90→1.60 | 4.10→4.55 | 1.00→1.00 | 0.0 | 40.0 | 20.0 | 35.0 |

A melhora da fronteira não garante melhora da seleção. Em P8 a defesa média dos escolhidos pelo beam caiu de 1,90 para 1,60. No livre, 9 das 20 escolhas do beam terminam com ar crítico sob feitiço e 12 não têm corte combinado aéreo. Essas categorias podem se sobrepor. A pressão média de 5,55 inclui 1,10 feitiço. O seletor satura a prioridade de pressão em dois e de bait em um, depois privilegia reserva, distância e o eixo da vez. Não exige um plano de finalização nem um piso de segurança nos cortes.

### Descoberta e repetição

Em 30 mil, a busca livre aleatória visitou 150.000 conjuntos distintos sem repetição entre seeds. No beam, 2.126 de 142.336 conjuntos apareceram em pelo menos duas seeds, mas nenhuma das vinte escolhas finais se repetiu. Em P7 e P8 o beam repetiu 40.250 de 79.565 e 40.532 de 79.495 conjuntos, respectivamente. Mesmo assim, apenas três dos 17 finalistas distintos de cada caso se repetiram.

A tabela conta execuções com a composição exata, incluindo formas, entre cinco por método em 30 mil. As duas últimas colunas contam, entre dez execuções, a presença dos nomes na fronteira local e entre os quatro escolhidos. Os métodos usam as mesmas seeds. P7 e P8 originais são excluídos por construção, embora possam reaparecer com outra forma.

| Deck | R | B | Fronteira | Escolhido |
|---|---:|---:|---:|---:|
| A | 0 | 1 | 0 | 0 |
| B | 0 | 1 | 0 | 0 |
| C | 0 | 2 | 0 | 0 |
| D | 0 | 4 | 0 | 0 |
| E | 0 | 1 | 1 | 0 |
| F | 0 | 1 | 1 | 0 |
| G | 3 | 4 | 7 | 0 |
| H | 2 | 5 | 7 | 1 |

E–H pertencem à referência empírica. A–D foram efetivamente visitados e acabaram dominados dentro das respectivas máscaras. Isso não implica que cada sucessor domine seu controle. E e F surgiram apenas nas avaliações 6.542 e 6.831 de uma seed cada. G e H apareceram sete vezes cada, mas só H chegou à seleção automática final, uma vez. A recorrência reflete também o espaço menor dos refinamentos e o viés de proposta. Não é probabilidade de vitória.

### Custo operacional

Os 30 tempos finais somam 5.541 segundos de execução individual em paralelo. Em 30 mil, a aleatória fez em média 340.238 propostas em P7 e 343.815 em P8. O beam fez 2.158.238 e 2.185.199, incluindo 662.870 e 658.386 repetições. O restante além das 30 mil avaliações são rejeições. A mutação de um deck já no limite de duas trocas frequentemente excede o limite ou revisita vizinhos.

**100 mil não foi executado.** Mesmo continuando os percursos seriam mais 2,1 milhões de avaliações, cerca de 216 minutos somados ao custo médio observado, sem contar piora da taxa de aceitação. Nos últimos 20 mil, o beam já exigiu 81,2 e 82,0 propostas por avaliação nos refinamentos, com teto cumulativo de 100. O alvo de 100 mil corresponde a cerca de 65% dos espaços locais estimados na 7A. Não assumi que o teto seria atingido. Diante do custo, retorno marginal e coleta em paralelo, encerrei a matriz comparável em 30 mil. Não alterei os algoritmos.

## Quatro testes humanos propostos

Seleção manual posterior à busca, a partir de fronteiras locais. Procurei um contraste por hipótese da [7A](phase7a.md), pelo menos uma carta com papel `objective`, uma janela de bait sem Horda e nenhuma dependência única nos cinco objetivos antes de perdas. Aceitei um caso sem construção. Todos usam Tower Princess, Horda Evo de ciclo 1 e segunda Evo de ciclo 2. Demais cartas básicas, sem heróis nem campeões.

| Teste | Oito cartas | Média | Cartas ≥ 5 |
|---|---|---:|---:|
| E · livre | Minion Horde Evo, Princess Evo, Hunter, Inferno Dragon, Mini P.E.K.K.A, Poison, Skeleton Barrel, Suspicious Bush | 3,625 | 1 |
| F · livre | Minion Horde Evo, Princess Evo, Bandit, Inferno Tower, Miner, Prince, Skeleton Barrel, Suspicious Bush | 3,625 | 3 |
| G · P7 | Minion Horde Evo, Skeleton Barrel Evo, Barbarian Barrel, Dart Goblin, Inferno Dragon, Miner, Prince, Tesla | 3,625 | 2 |
| H · P8 | Minion Horde Evo, Skeleton Barrel Evo, Barbarian Barrel, Fireball, Inferno Dragon, Miner, Princess, Tesla | 3,500 | 1 |

Todos compartilham Horda e Skeleton Barrel. G e H têm seis nomes comuns, um contraste deliberado de dois slots. E e F compartilham quatro. O portfólio cobre defesa móvel, construção pesada e duas variantes de Tesla. O viés para Skeleton Barrel restringe qualquer generalização a outras famílias.

### Comparação com os controles estruturais

Ar, chão e pesada contam rotas disjuntas. P inclui feitiços e P− os exclui por tipo. B mostra janelas totais e sem Horda. Pesada− mede o que sobra sob neutralização barata. Ar F e Ar C medem respostas aéreas restantes sob feitiço compartilhado e falha combinada, em cenários separados. Traço significa corte inaplicável. As médias excluem habilidades dos heróis de B, C, D, P7 e P8.

| Deck | Média | Ar/chão/pesada | P/P− | B | Pesada− | Ar F | Ar C |
|---|---:|---:|---:|---:|---:|---:|---:|
| A | 3,375 | 4/5/3 | 4/3 | 2/1 | 2 | 1 | — |
| E | 3,625 | 4/5/4 | 4/3 | 2/1 | 3 | 2 | — |
| B | 3,500 | 2/5/2 | 6/5 | 2/1 | 1 | 0 | — |
| F | 3,625 | 3/6/3 | 6/6 | 2/1 | 2 | 1 | 1 |
| P7 | 3,500 | 3/5/1 | 4/3 | 1/1 | 0 | 1 | 1 |
| C | 3,375 | 4/6/2 | 4/4 | 2/1 | 1 | 1 | 2 |
| G | 3,625 | 4/6/3 | 4/4 | 1/1 | 2 | 2 | 2 |
| P8 | 3,500 | 2/4/1 | 3/2 | 1/0 | 0 | 1 | 0 |
| D | 3,625 | 4/5/2 | 3/2 | 1/1 | 1 | 2 | 2 |
| H | 3,500 | 4/5/2 | 4/3 | 1/1 | 1 | 2 | 2 |

- **H primeiro, contra D.** Em P8 saem Goblin Gang e Valkyrie Hero. Entram Princess e Inferno Dragon. A diferença para D é apenas trocar Valkyrie Hero por Miner. Recupera-se uma ameaça de torre e cai o custo mantendo as duas reservas aéreas em cada corte. Vale observar se Miner força gasto e se a perda do controle terrestre de Valkyrie cobra mais do que a contagem de rotas revela. Sem Horda, só Inferno Dragon cobre defesa pesada.
- **G contra C e P7.** Saem Valkyrie Hero e Fireball de P7. Entram Prince e Inferno Dragon. Frente a C, saem Mini P.E.K.K.A Hero e Princess. A janela extra que usava Horda desaparece, mas Dart Goblin e Skeleton Barrel continuam elegíveis. Perde-se dano direto de Fireball e o custo sobe. Medir quantas vezes a segunda defesa pesada realmente está disponível após a primeira falhar. Comparar com H também isola a troca de Princess e Fireball por Dart Goblin e Prince.
- **E contra A.** Uma única troca de Spear Goblins por Inferno Dragon custa dois de elixir no deck. Hunter ganha companhia contra remoção compartilhada. A pressão contabilizada fica igual. Registrar se o ciclo mais caro atrasa a volta da resposta e se Hunter e Inferno Dragon permitem guardar a Horda sem construção.
- **F contra B.** Saem Dark Prince Hero, Mini P.E.K.K.A e Poison. Entram Prince, Inferno Tower e Miner. Mantém seis fontes sem depender de dano de feitiço, com três cartas caras e nenhum feitiço de remoção. Só Inferno Tower sobra no corte aéreo por feitiço e só Princess no combinado. Testar se a pressão dividida induz gasto antes de perder essa defesa. É o contraste ofensivo de maior risco.

Registrar oportunidades, inclusive as ignoradas pelo adversário, gasto efetivo do counter, segunda ameaça antes do retorno, mão, elixir e resposta remanescente. Alternar ordem e manter piloto e confronto comparáveis quando possível. Usar registros próprios do piloto, independentes da validação reservada.

## Auditoria do motor congelado

- **Pressão permissiva para inferir finalização.** Das 124 cartas principais, 35 recebem `independent` na base, incluindo 24 tropas, três construções e oito feitiços. Arrows, Earthquake, Fireball, Goblin Barrel, Lightning, Poison, Rocket e The Log contam uma unidade cada, assim como Miner. Remover todos também descarta Goblin Barrel, que tem papel de objetivo. P− é sensibilidade. Princess e Bandit ainda contam sem prova de dano.
- **Defesa sem objetivo explícito.** O exemplo X, fora da seleção, usa Minion Horde Evo, Dart Goblin Evo, Elite Barbarians, Inferno Tower, Little Prince, Prince, Princess e Suspicious Bush. Média 4, cinco respostas aéreas, sete terrestres, cinco pesadas e cinco pressões, sem papel `objective`. Cobre os cinco objetivos do estudo porque nenhum exige essa etiqueta. Isso admite uma lacuna ofensiva, sem provar que o deck seja incapaz de vencer. A habilidade de Little Prince custa mais 3 quando disponível.
- **Ausência de evidência.** O [cálculo de falhas](../clash_royale_stats/structural/failure.py) exige os dois tipos de exposição para o combinado. A, B e E não têm construção. O eixo fica ausente, sem bônus explícito. A [dominância](../clash_royale_stats/generation.py) separa máscaras diferentes, podendo preservar pontos difíceis de comparar. A seleção mistura máscaras sem penalizar a ausência. Não há base para declarar o risco baixo.
- **Redundância correlacionada.** Em G, após o corte barato, Prince e Inferno Dragon compartilham desvio e reset. O residual pesado é moderado mesmo com duas rotas. Em H a mesma carta, Inferno Dragon, serve para ar e defesa pesada. Somar funções superestima a disponibilidade simultânea. E e F empatam em custo médio, mas a economia do otimizador conta cartas de custo pelo menos cinco.
- **Bait condicional.** A [regra S3](../clash_royale_stats/structural/capabilities.py) exige ameaça crível, mesmo feitiço eficaz, gasto e segunda ação antes do retorno. O contador mede pares elegíveis. E e F têm duas janelas disjuntas só contando a Horda. Se o oponente ignora Princess ou Dart Goblin, a janela pretendida pode nunca abrir. A aceitação `solo_pressure` continua sem correspondência F1.

As [propostas futuras](phase7b-propostas.md) estão separadas da avaliação v1.0.0. Nenhum resultado competitivo entrou no estudo. A coleta e a Phase 6B ficaram independentes.

## Reprodução e dados

Executar na raiz com Python 3.12, usando um diretório temporário novo. O primeiro comando produz trajetórias e índices locais. O segundo gera o [CSV por seed](phase7b.csv), os [finalistas por execução](phase7b-picks.json) e a [evidência dos exemplos](phase7b-evidence.json). As [posições escolhidas](../experiments/phase7b-selection.json) começam em 1. O [replay](../experiments/phase7b_evidence.py) recalcula os decks com o motor e confere os eixos das ocorrências exatas.

```sh
PYTHONPATH=. nice -n 15 .venv/bin/python experiments/phase7b.py /tmp/p7b
PYTHONPATH=. nice -n 15 .venv/bin/python experiments/phase7b_analysis.py /tmp/p7b
```

No CSV, `all`, `front` e `pick` agregam avaliados, fronteira e quatro escolhas locais. `no_objective` usa papéis básicos, `spells` conta feitiços independentes, `missing` indica combinado aéreo sem eixo e `critical` indica residual aéreo crítico sob feitiço. As colunas de união, recorrência, interseção e Jaccard são comuns às cinco linhas da configuração. `exact` distingue formas, `names` as ignora, `pareto` e `finalists` usam nomes. As frações estão entre 0 e 1. Os tempos variam entre execuções.
