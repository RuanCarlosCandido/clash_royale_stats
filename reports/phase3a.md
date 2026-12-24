# Fase 3A · Viabilidade de uma base empírica externa

**Decisão de 24/12/2026 — avançar para um piloto estratificado de 100 jogadores.** A API oficial permite observar os dois decks de uma partida, reconstruir configurações e reconhecer uma partida vista dos dois lados. O obstáculo para validar um avaliador de decks é obter a mesma configuração com pilotos e adversários suficientemente diversos. Das 288 composições do recorte ranqueado, só 13 tiveram dez ou mais aparições e ao menos três pilotos. Esse corte é um diagnóstico de repetição, não um critério de validade.

A prova consultou históricos de **49 contas** e encontrou **1.111 eventos únicos**. A população observada é uma amostra de conveniência, com forte concentração em jogadores de elite. Os resultados não estimam a distribuição do jogo inteiro.

[Tabelas por modalidade e carta](phase3a-tables.md) · [Reprodução e scripts](../research/README.md) · Agregados locais em `data/phase3a/audit.json`

## 1. Inventário das fontes

Consulta documental em 24/12/2026. Apenas a API oficial alimentou as estatísticas. O acesso aos demais sites foi limitado à consulta de páginas públicas e formatos de exportação oferecidos pelos próprios sites. Não houve raspagem, criação de contas nem envio da chave da Supercell a terceiros.

| Fonte | Acesso e granularidade constatados | Uso possível e restrições |
|---|---|---|
| [Supercell, introdução oficial](https://developer.clashroyale.com/#/getting-started) | JSON UTF-8, token vinculado a IP, limites por chave. Histórico recente por tag, perfis, clãs, rankings e temporadas efetivamente consultados. | Fonte primária para partidas individuais. A [documentação de operações](https://developer.clashroyale.com/#/documentation) exigiu login no navegador isolado. Não foi possível auditar o catálogo completo ou confirmar uma cota numérica. |
| [RoyaleAPI](https://royaleapi.com/blog/sunset-api?lang=en) | O operador anunciou o encerramento da antiga API pública. O [proxy](https://docs.royaleapi.com/proxy) encaminha consultas oficiais. | Referência visual. O [suporte sobre replays](https://discuss.royaleapi.com/t/question-about-using-battle-replay-data-for-a-personal-machine-learning-project/49696) informa restrições ao compartilhamento. Não há aqui permissão confirmada para copiar históricos ou replays. |
| [Stats Royale](https://statsroyale.com/en/deckbuilder) | Interface de decks com filtros, partidas, taxa de vitória, coroas e custo. | Útil para conferência manual. Não confirmei exportação de microdados, desenho amostral completo ou licença para extração automatizada. |
| [SeeOk Scout](https://www.seecout.com/en/meta-report) | Relatório de 1×1 ranqueado com pelo menos um participante observado no Top 1.000 da temporada. Oferece Markdown e [JSON público](https://www.seecout.com/data/popular-decks.json), cuja resposta foi verificada. | Comparação de popularidade entre elites, observando datas e eventual uso da temporada anterior. São agregados selecionados. Não confirmei licença para redistribuição ou acesso às partidas individuais. |
| [RoyaleLabs](https://royalelabs.cc.cd/en/gelistirici/api) | Documenta API própria de leitura, JSON via HTTPS, chave própria e 60 requisições/minuto por chave. Perfis e clãs em cache, decks com uso, vitórias e tamanho amostral. O filtro minBattles aceita 100 a 10.000. | Possível verificação de agregados. A disponibilidade foi investigada por documentação, sem testar token. O filtro tende a excluir raridades. A cota é exclusiva desse serviço. |
| [Insights Royale](https://insightsroyale.com/methodology) | Expõe metodologia, estatísticas de decks e matchups. A amostra ranqueada privilegia Top 1.000 em 14 dias, podendo ampliar para jogadores monitorados em 28 dias. A [página institucional](https://insightsroyale.com/about) descreve MCP público de consultas agregadas. | Útil para comparar recortes de habilidade e período. Não confirmei exportação em massa por batalha nem autorização para replicar a base. |
| [Grandediw, Hugging Face](https://huggingface.co/datasets/Grandediw/clash-royale-battle) | Catálogo com campos de vencedor, perdedor, horário e modo, opção Parquet e licença MIT declarada. | Possível teste histórico de leitura. Proveniência, deduplicação, direitos sobre o material original, versão do jogo e representação de heróis atuais não foram validados. Não foi importado. |

O [guia oficial](https://developer.clashroyale.com/#/getting-started) remete à [política de conteúdo de fãs](https://supercell.com/en/fan-content-policy/). Também foram consultados os [termos gerais](https://supercell.com/en/terms-of-service/). Acesso técnico não demonstra autorização irrestrita de redistribuição, retenção indefinida ou exploração comercial. Antes de ampliar ou publicar, conferir as condições da conta de desenvolvedor e obter esclarecimento quando necessário. Manter identificadores privados, acesso restrito e prazo de descarte. Uma segunda fonte baseada na mesma API pode repetir as mesmas partidas e vieses.

## 2. Validação dos endpoints

GET sob `https://api.clashroyale.com/v1`. Todas as linhas abaixo tiveram HTTP 200, inclusive respostas vazias. BR designa 57000038, descoberto por countryCode. Tags foram codificadas com %23 e omitidas do relatório.

| Rota ou parâmetro | Evidência da execução |
|---|---|
| `/locations` | 262 entradas, incluindo Brasil |
| `/locations/global/seasons` | 146 identificadores, último 2026-11 |
| `/leaderboards` | 36 entradas. Inclui Merge Tactics e nomes nulos. Não são 36 rankings comparáveis de decks tradicionais. |
| `/locations/global/rankings/players?limit=8` e `/locations/BR/rankings/players?limit=2` | Ambas com zero itens. Não inferir descontinuação ou indisponibilidade permanente. |
| `/locations/global/pathoflegend/players?limit=8` | 8 itens, eloRating de 3.033 a 3.135 e cursor after |
| `/locations/BR/pathoflegend/players?limit=8` | 8 itens de 2.724 a 3.131, uma conta também no global |
| `/locations/global/pathoflegend/2026-11/rankings/players?limit=2` | 2 itens, ratings 3.985 e 3.953. Os históricos consultados são recentes, não da temporada solicitada. |
| `/locations/BR/rankings/clans?limit=2` | 2 clãs |
| `/clans?name=…&locationId=57000038&minMembers=15&limit=10` | Dez resultados em cada busca por Brasil e banana |
| `/clans/{tag}/members?limit=8` ou `limit=14` | 8 e 14 participantes, respectivamente |
| `/players/{tag}` | 5 perfis externos, um por estrato inicial. Troféus e currentPathOfLegendSeasonResult com liga, pontuação e rank por vezes nulo |
| `/players/{tag}/battlelog` | 49 requisições iniciais e 9 de repetição. Resposta em lista, com 0 a 40 entradas na amostra. Nenhuma paginação histórica demonstrada. |

O experimento usou HTTPS direto, uma chamada por vez e um segundo de pausa antes de cada requisição. Foram 67 respostas iniciais e nove adicionais, sem 429. Não houve teste de saturação. Não apareceram cabeçalhos de cota na rodada principal. Cache-Control dos históricos iniciais variou de 5 a 60 segundos de max-age, que não mede a latência de publicação. O script interrompe em 429 e informa Retry-After quando presente. O teto por chave permanece desconhecido.

## 3. Amostragem e observações

A rodada inicial decorreu de 21:12:50 a 21:16:43 UTC, incluindo as pausas entre etapas. Eliminamos a repetição de tags entre as listas antes das consultas. Em cada busca de clãs escolhemos o menor clanScore entre os dez retornados e a primeira página de membros limitada. Isto produz contraste, sem sorteio populacional.

| Origem, na ordem de inclusão | Contas novas | Registros brutos | Path of Legends brutos |
|---|---:|---:|---:|
| Global atual | 8 | 240 | 185 |
| Brasil atual | 7 | 210 | 172 |
| Temporada anterior | 2 | 60 | 60 |
| Clã A, 14.000 troféus nos oito membros | 8 | 288 | 31 |
| Clã B, 6.000 a 11.500 troféus | 14 | 38 | 0 |
| Adversários recentes dos cinco grupos | 10 | 298 | 145 |
| **Total** | **49** | **1.134** | **593** |

As últimas dez contas foram selecionadas deliberadamente para testar espelhamento, no máximo duas por grupo. Não são uma amostra aleatória de adversários. Os registros contêm 840 tags distintas contando participantes incidentais. Apenas as 49 contas da tabela tiveram o histórico consultado.

**Cobertura desigual.** Onze históricos vazios, todos do clã B. Dos demais, 25 tinham 30 entradas, cinco tinham 40, dois tinham 33 e os demais tinham 2, 3, 5, 32, 37 ou 39. Um retorno vazio não prova inatividade nem falha. A mediana da idade do registro mais antigo entre os 38 históricos não vazios foi 48,21 horas. O conjunto cobre de 05/11 a 24/12/2026 UTC, sem continuidade garantida. Selecionar apenas contas ativas apagaria o problema de cobertura da faixa intermediária.

**Deduplicação.** Usamos a função battle_id do MVP. O hash SHA-256 combina horário UTC com precisão preservada, ID de modo e as duas listas ordenadas de tags, ordenando também as equipes. Não inclui lado, resultado, nome ou rank. Houve 1.088 chaves observadas uma vez e 23 observadas duas vezes, sempre por contas distintas e com lados invertidos. Nenhuma divergência nas comparações de tag, coroas e assinaturas dos decks. Todos os registros puderam gerar chave e tinham a conta consultada em team. A sobreposição já existia no primeiro grupo de 39 contas, com 836 registros e 821 eventos únicos. Os dez adversários acrescentaram 298 registros e 290 eventos únicos.

A chave é empírica. Pode colidir se houver mesmo horário, equipes e modo para partidas distintas. Mudança de horário ou modo entre perspectivas pode gerar falsos negativos. Na próxima fase, manter a entidade partida e uma associação separada por observador e captura. Preservar divergências para revisão, inclusive liga, HP, níveis e campos exclusivos de cada perspectiva. O fingerprint verificado aqui não cobre todos esses campos.

**Reconsulta.** Após 1,77 a 2,62 minutos por conta, oito históricos repetiram as mesmas 252 chaves e um permaneceu vazio. Zero entradas e saídas nessa segunda leitura. Ela soma 1.798.144 bytes e 28,86 segundos em requisições. Excluímos a repetição de todas as distribuições principais. A janela curta não mede perdas em dias movimentados.

## 4. Granularidade, decks e qualidade

Houve 16 combinações de tipo, modo e ID. Path of Legends respondeu por 572 eventos únicos. Ladder apareceu como trail (102) e PvP (44), ambos com ID 72000006. Logo, só o ID não basta. Também distinguimos torneios, amistosos, guerra e eventos. A [tabela completa](phase3a-tables.md) mantém os tipos separados.

O recorte estrutural exige 1×1, deckSelection igual a collection, oito cartas e coroas nos dois lados. Das 1.111 partidas, saíram 96 de eventDeck, sete de draft, 23 duelos, 73 batalhas de barco e nove 2×2. Duelos incluíam 16 ou 24 cartas e barcos podiam trazer 12 em um lado. Não truncamos essas listas. Restaram 903 partidas e 1.806 lados, com **647 composições e 684 configurações**. Estes totais medem diversidade de estrutura. Não há taxa competitiva comum para esses modos.

### Recorte ranqueado

572 partidas, 1.144 lados, 288 composições e 298 configurações. Dez confrontos com composição igual dos dois lados. Dos 523 pares distintos de jogadores, 38 se enfrentaram mais de uma vez. A distribuição do leagueNumber na primeira perspectiva foi 524 na liga 7, dez na 6, sete na 5, dez na 3 e 21 na 1. Não imputar essa liga ao adversário. A consulta de perfil atual não reconstitui habilidade histórica.

| Campo ou medida | Observado |
|---|---:|
| Coroas, HP do rei, elixirLeaked e supportCards não nulos | 1.144/1.144 lados |
| HP de torres laterais não nulo | 1.020/1.144 |
| startingTrophies | 1.048/1.144 |
| trophyChange | 1.096/1.144 |
| globalRank | 816/1.144 |
| Cartas de deck | 9.152 |
| Base / evolução / herói | 6.385 / 2.187 / 580 |
| level igual ao maxLevel da própria carta | 9.024/9.152 |

O HP lateral nulo pode ser estrutural. Não substituir por zero automaticamente. Os níveis nativos variam com a raridade. Os pares mais comuns foram 16/16 (2.891), 11/11 (2.093), 8/8 (1.712), 14/14 (1.681) e 6/6 (647). No conjunto estrutural inteiro houve níveis brutos de 1 a 16. Modelar a distância ao máximo da carta e o limite de nível do modo. O jogo não forneceu um campo universal de habilidade.

Assinaturas seguem o MVP. Composição ordena os oito IDs. Configuração incorpora formas, campeão e tropa de torre. As variantes são inferidas no battlelog por evolutionLevel 1 com ícone de evolução ou 2 com ícone de herói. Os ícones isolados representam disponibilidade. Nenhum caso caiu na categoria desconhecida nesse recorte. Isso não valida ativações, dano, ordem de jogadas nem uma semântica imutável.

As cartas mais vistas foram Skeletons (521 lados), Void (321), The Log e Barbarian Barrel (310 cada) e Knight (301). Entre as formas especiais apareceram Archer Queen evoluída (280), Zap evoluído (133) e Electro Wizard herói (132). A tabela anexa detalha as frequências completas do ranqueado.

### Frequência e taxa de vitória

Cada lado conta como uma aparição. A mesma partida em espelho pode produzir duas aparições da mesma composição, uma vitória e uma derrota. Não há dois ensaios independentes. Não houve empate por coroas nesse recorte.

| Composição ranqueada por frequência, identificada por duas cartas | Aparições | Pilotos | Vitórias | Taxa bruta |
|---|---:|---:|---:|---:|
| Royal Hogs e Archer Queen | 83 | 15 | 53 | 63,9% |
| Giant e Dark Prince | 59 | 2 | 41 | 69,5% |
| Skeleton King e Suspicious Bush | 51 | 15 | 28 | 54,9% |

As oito cartas constam no anexo. A segunda linha ilustra o risco de atribuir ao deck o desempenho de dois pilotos. Das 288 composições, 197 apareceram uma única vez e 238 tiveram um só piloto. Apenas 28 chegaram a dez aparições. Exigir ainda três pilotos reduz esse número para 13.

| Taxa observada por composição, cada composição com peso igual | Quantidade |
|---|---:|
| 0% | 142 |
| Acima de 0% e abaixo de 40% | 22 |
| 40% a 60% inclusive | 29 |
| Acima de 60% e abaixo de 100% | 16 |
| 100% | 79 |

Assim, 221 das 288 taxas são extremas. Avaliar por taxa bruta favoreceria amostras mínimas. A média ponderada de todos os lados é mecanicamente 50% quando há um vencedor por partida. Não mede a qualidade da população.

**Balanceamento.** Nenhum dos 1.111 registros expôs versão inequívoca de patch. A [nota oficial de dezembro](https://supercell.com/en/games/clashroyale/blog/release-notes/december-2026-balance-changes/) registra atualizações em 8 e 16 de dezembro. Manter calendário externo com início, fim, fonte e precisão temporal. Quando houver apenas data, separar o dia da mudança e testar margens maiores. Temporada não substitui patch. Ao restringir o ranqueado à liga 7 e a partir de 17/12 UTC, restam 501 eventos, 241 composições e somente 12 com dez aparições e três pilotos.

## 5. Capacidade operacional

### Medições

A rodada principal transferiu 8.115.297 bytes de corpos JSON e ocupou 660.515 bytes para os envelopes gzip, incluindo metadados de captura. As chamadas somaram 129,58 s de espera e processamento HTTP. Os 49 históricos representaram 7.728.064 bytes e 75,23 s, média de 157.716 bytes e 1,535 s por histórico, mediana de 1,447 s. Os tempos incluem rede e leitura, sem o segundo de intervalo entre chamadas.

A auditoria local dos dados levou aproximadamente 0,48 s de parede e 0,45 s de CPU de usuário, com pico de 57.800 KiB de memória residente, medido com GNU time. Uma tabela SQLite em memória com chave, horário, ID de modo, índice temporal e JSON de cada evento único comprimido individualmente com zlib ocupou 2.514.944 bytes para 1.111 eventos, cerca de 2.264 bytes por evento. É um ensaio de armazenamento mínimo. Não mede o custo de gravar em disco com transações, tabelas normalizadas, observadores, índices adicionais, WAL ou backups.

### Projeções condicionais, sem tráfego adicional

Tomamos as 24 horas anteriores à captura de **cada conta**, não um dia civil completo. Na amostra inicial sem recrutamento por confrontos, 39 históricos cobriram 427 eventos únicos recentes, dos quais 378 elegíveis e 263 ranqueados. Com os dez adversários, foram 651 únicos, 556 elegíveis e 392 ranqueados. Essa diferença ilustra como recrutar quem acabou de jogar eleva a previsão. Não medimos uma taxa diária longitudinal.

Para a tabela, usamos apenas o rendimento de 427/39 por conta e 263/39 no ranqueado. Aplicamos os custos médios dos 49 logs. Hipóteses de oito consultas diárias por jogador, atividade e sobreposição constantes, sem consultas de perfil, redescoberta ou repetição por erro. MB decimais.

| Contas | GET/dia | Minutos por rodada sequencial | JSON MB/dia | Únicas/dia, todos os modos | Ranqueadas/dia | SQLite mínimo MB/dia |
|---:|---:|---:|---:|---:|---:|---:|
| 100 | 800 | 4,23 | 126 | 1.095 | 674 | 2,48 |
| 500 | 4.000 | 21,13 | 631 | 5.474 | 3.372 | 12,39 |
| 1.000 | 8.000 | 42,25 | 1.262 | 10.949 | 6.744 | 24,78 |

Fórmulas para N contas e intervalo H em horas

- GET/dia = 24N/H. Uma captura de perfil por dia acrescenta N consultas.
- Tempo de rodada em minutos = N × (1,535 + 1) / 60.
- Tráfego diário de corpos = GET/dia × 157.716 bytes.
- Eventos/dia = N × 427/39. Espaço/dia = eventos × 2.514.944/1.111 bytes. Para 1.000 contas isso equivale a cerca de 9 GB/ano antes dos custos adicionais.

Se a composição do painel se parecesse com a dos 49, a mesma extrapolação produziria 1.329, 6.643 e 13.286 eventos/dia. Esses são cenários de planejamento, sem intervalo de previsão estatístico. Compartilhamento de adversários pode aumentar com o painel e reduzir a produção única. Históricos vazios, feriados, temporadas e janelas truncadas podem mudar os números em ambas as direções.

### Cobertura e frequência

Nos 38 históricos não vazios, o registro mais antigo recuou pelo menos três horas em 37, seis horas em 33, doze horas em 30 e 24 horas em 26. Dos históricos com ao menos 30 entradas, nenhum ficou aquém de três horas, quatro ficaram aquém de seis, sete de doze e onze de 24. Entre todos os históricos, a exceção de três horas tinha apenas duas entradas. Esse diagnóstico mede alcance temporal, sem provar que todos os jogos foram publicados.

Começar em **três horas**, com chamadas espaçadas. Em um subconjunto sentinela, comparar a união de capturas mais frequentes com a reconstrução simulada de intervalos maiores. Medir o percentual de eventos recuperados por estrato, o número de janelas consecutivas sem interseção, falhas, cache, latência e truncamento. Ausência de sobreposição com duas listas cheias é um alerta, não uma contagem de partidas perdidas. Nem o sentinela identifica partidas nunca expostas pela API. Reduzir o intervalo só onde os resultados e a cota permitirem. Em 429, suspender a fila e observar Retry-After.

**Python e SQLite continuam adequados para o piloto.** Uma rodada sequencial de 1.000 caberia no intervalo pela latência observada, mas a cota real e a estabilidade prolongada não foram demonstradas. Usar outro banco, um escritor, transações em lotes, índices por tempo/modo e relações de observação. Separar respostas brutas com retenção limitada dos registros deduplicados. Medir tamanho real, tempo de consulta e restauração antes de crescer.

## 6. Amostragem e vieses

Proposta de painel inicial de 100 contas, sujeita à disponibilidade e às regras da API

- 20 de rankings atuais em regiões e posições diferentes, incluindo posições fora das primeiras páginas quando a paginação permitir.
- 60 de vários clãs e faixas de troféus, com sorteio dentro de cada faixa, variedade de pontuação de clã e limite de concentração por clã. Incluir explicitamente a faixa intermediária. Troféus do clã não substituem os do membro.
- 20 para um painel separado de adversários recentes, com sorteio por modo e registro do mecanismo de recrutamento. Evitar expansão recursiva. Relatar o efeito de remover esse grupo.

Preservar a origem de cada inclusão, a data de entrada e as contas sem partidas. Planejar rotações em datas fixas. Não substituir silenciosamente jogadores inativos por jogadores ativos. Reservar parte dos grupos para validação antes de examinar desempenho. Manter a coorte pessoal completamente separada.

| Problema | Mitigação verificável | Limite residual |
|---|---|---|
| Viés de elite, região e clã | Publicar contagens por estrato e repetir estimativas com peso igual por conta e por partida | Sem uma lista completa de jogadores e probabilidades de inclusão, não há ponderação global defensável |
| Habilidade e especialização | Comparar dentro de liga, nível e período, procurar variação do mesmo piloto entre decks, limitar contribuição individual | Quem escolhe o deck também escolhe quando jogar. Habilidade e prática não são totalmente observadas |
| Popularidade e taxas extremas | Manter bins de uso, número de pilotos, incerteza e suporte mínimo. Registrar decks raros sem rótulo conclusivo | Para muitas composições faltará repetição mesmo em bases grandes |
| Eventos, modos, patches e níveis | Separar por tipo, ID, seleção, configuração, liga, calendário e regras de nível | Interações e efeitos de aprendizagem podem mudar dentro do mesmo período |
| Dependência | Manter os dois lados juntos, bloquear por piloto e período, verificar pares repetidos, comparar resultados sem espelhos | Adversários compartilhados conectam grupos. Erros independentes por lado seriam otimistas |
| Janela móvel | Sentinelas, carimbo de captura e cálculo de interseções entre consultas | Jogos omitidos entre duas janelas sem qualquer registro são irrecuperáveis |

## 7. Benchmark proposto

**Unidade de evidência.** Uma partida canônica com dois participantes ligados, mais uma tabela de proveniência por coleta. Para cada composição e configuração, guardar cartas, formas equipadas, tropa de torre, nível nativo e máximo, modo, evento, liga observada, coorte, período UTC, versão inferida de balanceamento e sua incerteza. Usar identificadores internos pseudonimizados e guardar o vínculo de captura separadamente.

**Unidade de comparação.** Configuração × modo × estrato competitivo × período de balanceamento. Informar partidas únicas, aparições, espelhos, vitórias, derrotas, empates, adversários distintos, pilotos, concentração no principal piloto, diversidade de matchups e dias. Descrever separadamente sinergias e pares adversários com seus denominadores. Comparar contra o mesmo conjunto de adversários apenas onde houver suporte comum. Não atribuir efeito causal a uma combinação frequente.

**Rótulos e incerteza.** Definir no desenvolvimento uma referência de desempenho por estrato e uma margem prática. Testar 2, 3 e 5 pp como na Fase 2. Aplicar aos resultados futuros da configuração um intervalo para a diferença em relação à referência. Rotular como alto se todo o intervalo estiver acima da margem positiva, baixo se estiver abaixo da negativa e intermediário se estiver contido na faixa de equivalência. Caso contrário, marcar inconclusivo. Um intervalo amplo cruzando zero não demonstra desempenho mediano. Selecionar nível de credibilidade e requisitos de suporte por calibração e registrar os valores antes do teste.

O Beta(1+W,1+L) da fase anterior serve como resumo inicial apenas entre resultados binários, com empates reportados separadamente. Para o benchmark, confrontar esses intervalos com reamostragem por blocos de piloto e tempo, mantendo vínculos de partida, e análise de retirada de um piloto por vez. Sem diversidade de pilotos, não publicar rótulo forte. Não tratar as duas perspectivas como independentes.

**Cobertura.** Manter um conjunto natural com frequências reais da amostra e outro diagnóstico com faixas de uso e desempenho equilibradas. Amostrar famílias populares e raras, configurações alternativas, confrontos favoráveis e desfavoráveis. Definir famílias por protocolo prévio de sobreposição de cartas e revisão humana cega ao resultado. Registrar arquétipos por anotação independente com casos ambíguos, sem classificador nesta fase. Incluir composições medianas, fracas e inconclusivas. Não selecionar só vencedores nem preencher cotas inventando rótulos.

**Separação e vazamento.**

1. Congelar a descoberta e as regras de agrupamento em um período de desenvolvimento. Deduplicar antes de qualquer divisão. Nunca separar os lados da partida ou reaproveitar estatísticas calculadas com dados futuros.
2. Reservar um período posterior para calibrar suporte, margens e limiares. Dentro de cada patch reservar janelas cronológicas e excluir janelas de transição. Tratar generalização para outro patch como teste à parte.
3. Congelar critérios, participantes e versões antes de abrir a validação futura. Usar painéis de pilotos reservados. No teste estrito excluir confrontos com qualquer participante já usado no desenvolvimento ou calibração, inclusive como adversário. Informar perdas e comparar a distribuição restante.
4. Manter um teste adicional com famílias inteiras inéditas, agrupando variações de slots e substituições próximas. Verificar interseções de IDs, pilotos e famílias conforme o objetivo de cada teste. Se bloquear simultaneamente todas as dimensões esvaziar o conjunto, publicar testes separados de generalização temporal, por piloto e por família, explicitando o que ainda é compartilhado.
5. Avaliar futuramente se uma lista curta preserva candidatos de bom desempenho, a perda em relação ao melhor disponível, erros de descarte e cobertura por estrato. Comparar com seleção por popularidade e amostragem aleatória sob o mesmo orçamento. Reportar incerteza e a parcela sem rótulo. Agregados externos sem identidade de eventos não certificam independência.

## 8. Recomendação para a Fase 3B

Executar um piloto de duração definida, inicialmente duas semanas com 100 contas e auditoria diária da cobertura. Registrar mudanças de balanceamento e estender o período se não houver janela homogênea. Priorizar o recrutamento intermediário e a observação longitudinal antes de expandir para 500 ou 1.000. Medir o rendimento de novas configurações com múltiplos pilotos, a concentração, a recuperação nos sentinelas, as perdas por bloqueio e o custo em disco por evento.

Avançar de escala apenas se houver ganho de suporte independente nos estratos pretendidos, espaço na cota e autorização de uso compatível. Se a faixa intermediária continuar ausente, rever o recrutamento. Se quase todos os intervalos permanecerem inconclusivos, ampliar o tempo ou rever a unidade de comparação antes de construir rótulos. O benchmark ainda não está validado. Nenhum avaliador, serviço permanente ou recomendador foi implementado.
