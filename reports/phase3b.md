# Fase 3B · Painel longitudinal e benchmark preliminar

**24/12/2026, UTC.** O piloto pode começar com 100 contas. A primeira rodada encontrou 21 grupos de composição com dez partidas e três pilotos, mas 13 deles dependeram de um só piloto para mais da metade das aparições. A prioridade para os próximos 14 dias é verificar se surgem pilotos independentes para as mesmas configurações, especialmente fora da elite. Ainda não há fundamento para atribuir qualidade intrínseca a um deck.

[Operação e reprodução](../README.md#population-pilot-phase-3b) · [Configuração](../population.toml) · [Viabilidade anterior](phase3a.md)

## O que foi medido

A importação local preservou 1.386 observações, incluindo as nove reconsultas da fase anterior, e 1.111 eventos únicos. Dos 903 eventos estruturalmente elegíveis na Fase 3A, 49 de guerra não informavam tropa de torre. O novo filtro de configuração marcou esses 49 como incompletos. Os 208 incompatíveis também continuam no banco. Restaram 854 elegíveis da base anterior, analisáveis separadamente com `--panel legacy`.

A descoberta fez 17 consultas autenticadas à API oficial. O painel fixo tem 70 contas e o rotativo tem 30. O primeiro recrutamento seguiu o ciclo de fontes configurado, com seleção aleatória dentro dos grupos e exclusão de tags repetidas.

| Origem | Fixas | Rotativas | Históricos vazios | Observações na primeira rodada |
|---|---:|---:|---:|---:|
| Rankings regionais | 19 | 6 | 0 | 750 |
| Clãs, abaixo de 9.000 troféus | 17 | 8 | 6 | 544 |
| Demais membros de clãs | 15 | 10 | 2 | 722 |
| Adversários em partidas de ligas 2 a 6 | 8 | 5 | 0 | 419 |
| Outros adversários | 11 | 1 | 0 | 374 |
| **Total** | **70** | **30** | **8** | **2.809** |

Entre os 75 recrutados por ranking ou clã, o local de descoberta foi Brasil para 13, Alemanha para 23, Japão para 24 e Estados Unidos para 15. Não é informação sobre residência. As outras 25 contas vieram de adversários da base anterior. A liga do registro caracteriza o contexto observado e não prova a habilidade de cada lado. Troféus mais baixos também não provam inexperiência. Não havia candidatos com tipo de partida explicitamente associado a desafio no recrutamento. Torneios não foram reclassificados como desafios. Essa lacuna permanece.

O plano não depende de um único clã ou ranking, mas favorece adversários ativos, regiões e consultas de clã escolhidas. As 100 vagas não equivalem a 100 jogadores jogando diariamente. Na rodada inicial 92 históricos tinham registros e 72 contas mostraram alguma partida nas 24 horas anteriores à própria consulta. Um histórico vazio ou antigo não comprova abandono do jogo. Não retirar essas contas do denominador.

## Primeira coleta autenticada

A execução 3 levou 279,89 segundos, de 21:27:49 a 21:32:29 UTC. Consultou 100 históricos e cinco perfis. As 2.809 observações correspondem a 2.800 eventos distintos. Nove aparições foram adicionais dentro da rodada e 120 eventos já constavam na base anterior. Assim, 2.680 eventos entraram pela primeira vez no banco. O arquivo SQLite cresceu 27.308.032 bytes nessa execução, incluindo os registros comprimidos, índices, proveniência e tabelas normalizadas.

O recorte dos painéis inclui eventos compartilhados com a fase anterior quando observados novamente. Contamos 2.126 partidas elegíveis, 4.252 aparições, 2.134 diretamente observadas pelo histórico do próprio piloto e 2.118 incidentais. Em 1.296 partidas ranqueadas apareceram 843 composições. A mesma composição pode estar em mais de um contexto.

| Unidade dentro de cada contexto | Linhas | ≥10 jogos e 3 pilotos | ≥30 e 5 | ≥100 e 10 | ≥300 e 20 |
|---|---:|---:|---:|---:|---:|
| Composição | 1.917 | 21 | 4 | 0 | 0 |
| Configuração | 1.968 | 19 | 4 | 0 | 0 |

Ao todo, foram 1.653 composições distintas. Todos os 21 grupos que atingiram 10/3 pertencem ao ranqueado. Dentre as 945 linhas ranqueadas de composição, 827 tiveram apenas um piloto. As quatro faixas da tabela são cumulativas. Não atestam significância. A primeira carga recuperou históricos anteriores ao início do painel. Seu rendimento de 9,88 cruzamentos de 10/3 por mil jogos elegíveis não é uma previsão do rendimento diário.

### Concentração e dependência

Nos 21 grupos de composição com 10/3, a participação mediana do piloto dominante foi 61,54% e a mediana do número efetivo de pilotos foi 2,19. Em um exemplo com 16 partidas, três pilotos contribuíram com 14, uma e uma aparição. A soma dos quadrados das participações (HHI) foi 0,7734 e o inverso, 1,29 pilotos igualmente representados. Isso mede diversidade de contribuição, não uma quantidade equivalente de partidas independentes.

O benchmark mantém inclusive linhas raras, extremas e inconclusivas. As taxas incluem empates no denominador. Espelhos contam como uma partida, mas podem ter duas aparições. O intervalo de Wilson de 95% serve como referência sob independência. Repetição de pilotos, adversários, dias e pareamentos torna essa hipótese fraca. O intervalo de taxas ao retirar um piloto por vez mede sensibilidade e não é um intervalo de confiança. Antes de validar um algoritmo, exigir análise por blocos de jogador e tempo e comparar com amostras sem espelhos.

### Períodos e risco de vazamento

O calendário usa as [notas oficiais de dezembro](https://supercell.com/en/games/clashroyale/blog/release-notes/december-2026-balance-changes/). Os dias 8 e 16 ficam fora das janelas conhecidas. A última janela está verificada até 24 de dezembro inclusive. **A partir de 25/12 as partidas permanecem desconhecidas e separadas por dia até nova revisão.** Não extrapolar automaticamente a validade do patch. Guardar uma cópia do calendário junto de cada versão de benchmark. Das 1.917 linhas por composição, 201 estavam em dias de balanceamento desconhecido.

Para medir risco de vazamento, fizemos uma divisão retrospectiva das partidas da primeira coleta em Path of Legends, liga observada 7, no período de balanceamento iniciado após 16/12. O corte usa o horário da batalha, sem considerar a data em que foi recuperada. Mantivemos os dois lados juntos. Para cada bloco, verificamos se qualquer conta ou qualquer conjunto de sete das oito cartas já aparecia em blocos anteriores.

| Período UTC | Eventos | Algum piloto repetido | Composição repetida | Sete cartas em comum | Retidos com bloqueio estrito |
|---|---:|---:|---:|---:|---:|
| Desenvolvimento, 17 a 21/12 | 40 | — | — | — | 40 |
| Calibração, 22 e 23/12 | 283 | 55 | 89 | 121 | 143 |
| Validação, 24/12 até a coleta | 507 | 212 | 382 | 478 | 29 |

As colunas de sobreposição se intersectam. Apenas 29 de 507 eventos de validação sobreviveram ao bloqueio simultâneo. Isso revela um custo adicional de seleção, pois o teste resultante privilegia novidades. Para uma validação futura, congelar as datas antes da observação, reservar pilotos e famílias inteiras e impedir uso de estatísticas posteriores ao corte. Reportar generalização temporal, por piloto e por família também em testes separados. O critério de sete cartas é uma aproximação operacional, sem taxonomia de arquétipos. O diagnóstico não produz um conjunto de validação independente certificado.

## Segunda consulta e auditoria

A execução 4 terminou às 21:37:26 UTC, após 296,37 segundos. A descoberta e as duas coletas totalizaram 227 requisições, todas HTTP 200, incluindo dez leituras de perfil. Não houve erros de transporte nem 429. Isso não confirma uma cota. Os testes simularam erros, contenção do lock e rotação. O timer não foi ativado e a rotação semanal ainda não ocorreu em produção.

| Indicador | Primeira | Segunda |
|---|---:|---:|
| Históricos | 100 | 100 |
| Observações | 2.809 | 2.809 |
| Eventos novos no banco | 2.680 | 8 |
| Observações de eventos já gravados | 129 | 2.801 |
| Jogos elegíveis novos para os painéis | 2.126 | 8 |
| Novos pilotos no recorte elegível | 1.973 | 8 |
| Composições inéditas no recorte | 1.653 | 6 |
| Novos grupos 10/3 | 21 | 0 |

As contas foram consultadas com poucos minutos de diferença. Oito históricos mudaram. Não detectamos perda completa de sobreposição em listas consecutivas não vazias. Essa janela não comprova cobertura em três horas. Para separar atividade real de erro de importação, reproduzimos em memória os 100 históricos da primeira coleta duas vezes, usando uma nova identidade de captura por conta e repetindo a mesma identidade no segundo passe. Houve 2.809 observações de auditoria adicionais e zero novas partidas, cargas brutas distintas, participantes ou cartas. A cópia foi descartada.

**Banco inteiro**, incluindo a fase anterior, em `data/population.sqlite` — 39.796.736 bytes, 7.004 observações, 3.799 partidas únicas. Dessas, 45 têm dois observadores distintos, 2.906 atendem ao filtro estrutural, 735 têm formato incompatível e 158 estão incompletas. A auditoria não encontrou conflitos nas assinaturas conferidas, observações inválidas, contagens inconsistentes ou violações de chave estrangeira. Preservamos perspectivas diferentes. A chave canônica não garante que o servidor nunca altere horários ou modos entre respostas.

**Benchmark dos painéis**, sem a inclusão automática de registros exclusivos da Fase 3A — 2.134 partidas elegíveis e 1.659 composições. O arquivo `exports/population/benchmark.json` tem 1.975 linhas de configuração e contexto, com 19 em 10/3 e quatro em 30/5. Nenhuma atingiu 100/10. A consulta específica de Minion Horde encontrou 77 aparições na forma base e 162 como evolução, distribuídas por 40 e 39 composições distintas, respectivamente. Pode haver sobreposição entre essas listas. Nenhum dos dois recortes atingiu 10/3 por composição e contexto.

Os resultados locais em `exports/population/` incluem first-coverage.json, first-decks.json, first-benchmark.json, first-split.json, second-coverage.json, coverage.json, decks.json, benchmark.json, audit.json, status.json, split.json, horde-base.json, horde-evolution.json e calendar.toml. O arquivo players.json contém identificadores privados. Os relatórios filtrados por execução usam a classificação de qualidade e o calendário em vigor na consulta. Não sobrescrever versões congeladas ao atualizar o calendário.

## Acompanhamento a partir da ativação

Os 14 dias são um horizonte de revisão. O timer permanece desligado até ativação manual e não encerra automaticamente. Usar o horário de ativação como início do piloto e guardar as execuções 1 a 4 como referência separada. Os filtros start e end usam o instante da partida. Para contar o que chegou em uma coleta, usar run e o histórico operacional. Salvar cada balanço com uma cópia do calendário.

| Marco | O que verificar | Decisão |
|---|---|---|
| 1 dia | Conferir aproximadamente oito disparos por dia completo, duração, 401/403/429, sobreposição das janelas, contas com e sem atividade recente e tamanho do arquivo | Corrigir autenticação e lacunas antes de aumentar frequência. Verificar a cobertura do calendário. |
| 3 dias | Comparar fixos e rotativos por modo, região de origem e grupo. Medir crescimento de pilotos, composições e dias distintos, inclusive na faixa com mais históricos vazios | Se o aumento vier dos mesmos pilotos, rever as fontes de recrutamento. Não substituir silenciosamente quem não jogou. |
| 7 dias | Conferir a primeira rotação por tempo de inscrição, retenção dos fixos, entradas e saídas, custo de descoberta e disponibilidade de candidatos de desafios | Comparar o rendimento da nova coorte com o painel fixo em janelas iguais. Separar histórico recuperado no ingresso de partidas posteriores à entrada. |
| 14 dias | Medir cruzamentos de 10/3, 30/5, 100/10 e 300/20, dominância, HHI, dias, adversários e resultados do bloqueio temporal. Repetir por configuração, patch e estrato | Expandir somente se o ganho de evidência diversificada justificar custo e cota. Se a maioria continuar concentrada, priorizar amostragem diferenciada e mais tempo. |

Comparar janelas com o mesmo calendário. Calcular o rendimento marginal como mil vezes a soma de novos cruzamentos 10/3 dividida pela soma de novos jogos elegíveis do painel. Não fazer média simples das taxas diárias. Examinar também quantos grupos já maduros passaram a depender menos do piloto dominante. Uma fração alta de duplicatas pode ser normal em janelas sobrepostas. Ausência de interseção entre janelas não vazias exige investigação, mas não quantifica perdas.

A seleção direcionada usa outros pilotos de uma composição específica e acrescenta vagas separadas. Consultar com `--panel targeted`. Não somar as contagens dos painéis, pois um evento pode ter várias fontes. A base não inclui um avaliador de decks nem rótulos automáticos de qualidade. As duas leituras iniciais não medem estabilidade longitudinal, efeito da rotação ou capacidade de 1.000 contas. A janela móvel, o viés de habilidade e a falta de cotas confirmadas permanecem limitações.
