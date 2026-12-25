# Phase 5 — Onde a estratégia pode falhar

**Versão 1.0.0 · 25 de dezembro de 2026**

Em sete das oito configurações pessoais, a Minion Horde é a única carta
com o papel documentado de defesa contra alvos duráveis. A oitava dispõe
também de Hunter. Essa concentração importa quando o plano depende de
conter uma frente pesada. Ter várias cartas que atingem tropas aéreas
não resolve, por si só, essa dependência.

A versão usa a [base congelada](../knowledge/2026-12-25/SHA256SUMS) e o
[contrato estrutural](../clash_royale_stats/structural/METHOD.md).
O SHA-256 do motor é
`5d13ac93b175b6bb90d831e85ef4e402e6d38c48b5629aac96efa90919c74a8f`.
O comando `structural validate` verifica o congelamento e executa os
onze exemplos públicos. O identificador cobre também os leitores e os
critérios qualitativos.

## O que as fichas sustentam

É possível consultar alvos, custos nominais, papéis interpretados,
condições de ativação, alternativas sem cartas em comum e consequências
de indisponibilidades definidas. Cada linha de falha remete à regra F1,
às rotas consideradas e às cartas. A análise completa inclui a ficha por
estado, a identificação das fontes e as incertezas. Frequência permanece
Unknown em todos os casos.

O ponto de partida é a estratégia. Por exemplo, na primeira configuração
local, sob a hipótese declarada de reactive_bait, preservar a defesa é
essencial. Se a remoção barata for letal para a Horda e a Tesla estiver
neutralizada na mesma janela, as duas respostas aéreas primárias de campo
ficam comprometidas. Com essa ameaça prioritária, o impacto passa a
Critical. Ainda há Fireball como intervenção parcial e Tower Princess como
apoio fixo. A mesma perda deixa três rotas terrestres primárias no modelo.
Se o objetivo explícito for apenas ciclar, a severidade aérea passa a
Moderate. A mudança descreve a prioridade dada à perda.

## Oito configurações pessoais

A projeção privada selecionou apenas nomes e variantes da equipe no
assento zero, agrupando por partida e retendo composições distintas.
SQLite foi aberto em mode=ro com query_only. Não houve exposição incidental
identificada a resultados pessoais ou populacionais. A coleta não foi
alterada. As listas completas, as análises e as comparações estão em
`exports/structural/`, fora do Git. P1 a P8 seguem a ordem lexicográfica
das composições agrupadas por ID de carta. São os casos local-1 a local-8
do relatório local. Todas usam Tower Princess e Horda evoluída.
A leitura em modalidade padrão na data congelada é uma premissa analítica.
Não reconstruímos as regras históricas de cada partida.

| Caso | Investimento nas oito cartas | Resposta aérea de campo além da Horda | Após remoção barata da Horda e interrupção da construção |
|---|---:|---|---|
| P1 | 25 | Tesla | Nenhuma rota primária restante |
| P2 | 24 | Spear Goblins e Tesla | Spear Goblins, também expostos a área |
| P3 | 27 | Hunter e Tesla | Hunter, dependente de proximidade |
| P4 | 29 | Dart Goblin e Tesla | Dart Goblin, dependente de alcance |
| P5 | 28 | Dart Goblin | Bomb Tower já não cobre o ar |
| P6 | 28 | Dart Goblin | Mortar já não cobre o ar |
| P7 | 28 | Dart Goblin e Tesla | Dart Goblin |
| P8 | 28 | Tesla | Nenhuma rota primária restante, lanceiros da Goblin Gang como apoio parcial |

Em P5 e P6 não há corte duplo aplicável à capacidade aérea. Há outro
problema. Se o adversário dispuser de resposta de feitiço eficaz contra
cada alternativa ao longo das jogadas, Horda e Dart Goblin compartilham
exposição. O residual de shared_spell para ar é High. Isso não exige que
um único lançamento atinja ambos. Em P2 a hipótese específica de remoção
barata só corta a Horda. A área comum ainda pode alcançar os lanceiros.
O registro seletivo de remoção barata limita a generalização.

## Substituições controladas

| Contraste | Ganho ou mudança | Dependência ou custo |
|---|---|---|
| Horda base → evolução, demais slots de P7 fixos | Após um ciclo, cada sobrevivente do primeiro dano não letal pode entrar em proteção temporária | A leitura secundária aponta três segundos e redução de movimento e ataque. Não há proteção inicial garantida |
| Tesla → Bomb Tower, P7 → P5 | Mais uma fonte de controle de enxames e padrão de área terrestre, mesmo custo | Sai um alvo aéreo primário. O residual aéreo sob feitiço compartilhado passa de Moderate a High |
| Skeleton Barrel → Hog Rider, ambos base | Mantém pressão independente e muda de carga aérea para avanço terrestre | Total de 28 para 29. Sai um participante da hipótese de isca e permanece a possibilidade de distração |
| Dart Goblin → Goblin Gang, P7 → P8 | Pressão dividida e vários corpos pelo mesmo custo | Pressão autônoma passa a condicional. Só parte do grupo atinge o ar |
| Skeleton Barrel base → evolução em P7 | A liberação pode ocorrer no limiar de vida ou na chegada | Depende do ciclo e do gatilho. A quantidade primária evoluída continua incerta |

O controle do Hog usa `Barrel.json` e `Hog.json`. Uma comparação direta
entre P4 e P7 também mudaria a evolução equipada na Tesla. Em todos os
contrastes, a entrada e a saída de uma carta podem mudar os provedores
sem adicionar ou remover o nome de uma capacidade do deck.

## Casos públicos e hipóteses

Os [onze exemplos](../clash_royale_stats/structural/cases.json) usam formas
base. Em cycle, um atacante breve e uma defensora de alcance compartilham
o alvo aéreo. Em siege, a neutralização da estrutura compromete o próprio
cerco. Em control, Graveyard precisa de uma rota de apoio no modelo. Em
beatdown e air beatdown, separar frente e escolta torna visível a perda
de contato. Em bridge spam, distração e reset comprometem rotas distintas.
Em split, duas respostas aéreas compartilham exposição a feitiço. Em
spell cycle distinguimos dano incremental e pressão independente.

O híbrido tem três candidatos aéreos primários, todos expostos a área.
O exemplo swarm tem apenas um. Em bait, o par de iscas exige que a
primeira ameace de fato, atraia o recurso correto e deixe tempo para
exploração pela segunda. A disponibilidade real dessa sequência permanece
inconclusiva. A contagem de linhas de falha varia com a quantidade de
rotas testadas e não serve para ordenar decks.

## O que falta e como validar

* **Impedimentos.** Sem períodos, níveis, posições e tempos compatíveis,
  não se determina letalidade, sobrevivência, troca líquida ou chegada à
  torre. A divergência de DPS da Horda impede usar um valor único. Sem
  mão, ciclo, custo manual confiável e estado de ativação não se promete
  resposta disponível. Mirror e custos conflitantes suspendem a soma.
* **Hipóteses.** O parceiro de escolta, a intenção inferida e a capacidade
  de forçar um feitiço precisam de revisão contextual. Ausência de um
  rótulo pode ser lacuna documental. Não inferimos segurança, arquétipo
  definitivo nem superioridade.
* **Phase 6.** Registrar antecipadamente versão, hipóteses, unidade de
  análise, critérios de exclusão e objetivos. Gerar e guardar as análises
  antes de vincular resultados numa etapa separada. Reservar período
  posterior, separar jogadores e variantes próximas entre conjuntos,
  estratificar por modalidade e versão e publicar cobertura e incerteza.
  Comparar concentrações e cortes compartilhados com referências simples,
  controlando diferenças de nível e composição adversária. Verificar
  sequências e gatilhos em replays anotados por revisores independentes.
  O battlelog isolado não observa a sequência causal. Uma associação com
  desfecho não confirma o mecanismo.

A suíte completa passou em 134 testes, incluindo 47 da Phase 5. Há casos
mínimos por ameaça, permutações, variação de objetivos e formas, cortes
comuns, custos incertos, slots, congelamento e execução sem SQLite.
Esses testes verificam a implementação. A validade empírica continua aberta.
