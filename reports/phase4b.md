# Phase 4B — Conhecimento de cartas e auditoria

**25 de dezembro de 2026.** Recomendo a versão [2026-12-25](../knowledge/2026-12-25/SHA256SUMS)
para iniciar a Phase 5 com análises qualitativas. As evidências ainda não
sustentam previsões de trocas exatas ou de sobrevivência por nível.

## Cobertura

A projeção da captura privada de [GET /cards](https://api.clashroyale.com/v1/cards)
de 24/12 reproduziu integralmente o [inventário](../knowledge/2026-12-25/catalog.json).
O escopo contém 124 cartas principais e quatro tropas de torre. Os nove
campeões são uma raridade dentro desse conjunto. As chaves de imagem indicam
46 evoluções e 18 heróis. Cinco cartas admitem as duas alternativas.
A captura delimita o catálogo. Não houve nova consulta autenticada em 25/12.

| Forma | Fichas | Nível 1 sem pendência | Perfil funcional | Ficha detalhada ou amostra |
|---|---:|---:|---:|---:|
| Base | 128 | 126 | 128 | 43 |
| Evolução | 46 | 44 | 46 | 12 |
| Herói | 18 | 18 | 18 | 3 |
| Total | 192 | 188 | 192 | 58 |

O [relatório reproduzível](phase4b-coverage.json) identifica cada ficha em
`profiles.rows`. Há 144 fichas de tropas, 18 de construções, 26 de feitiços
e quatro de torre. Respectivamente 47, 2, 8 e 1 possuem detalhe do piloto
ou amostra adicional. Em 55 fichas há entidades auxiliares nomeadas.
As 37 fichas do piloto permanecem disponíveis. As 21 amostras novas não
transferem números para evoluções ou heróis. Há ainda 30 alterações numéricas
em 19 fichas, com escopo próprio e possível sobreposição.

**O que existe para todas as cartas.** Cada ID tem nome, raridade, tipo, slot,
formas sinalizadas, implantação, tratamento de custo, alvo primário ou indicação
de ataque indireto, descrição mecânica e perfil funcional. A torre dispensa
custo de implantação. [Mirror](https://liquipedia.net/clashroyale/Mirror)
depende da última jogada elegível e acrescenta um elixir.
[Spirit Empress](https://liquipedia.net/clashroyale/Spirit_Empress) distingue
a unidade terrestre de 3 da aérea de 6. A API informa 6.

O nível 1 exige preenchimento dos campos fundamentais aplicáveis e ausência
de conflito aberto nesse conjunto. O nível 2 exige papéis, riscos, contexto
de pressão e condição de exercício. São critérios de representação.
A existência de um perfil não certifica todas as funções possíveis. O nível 3
é parcial. Nas fichas há 47 registros de vida, 50 de dano, 43 de intervalo,
48 de alcance e 11 de raio primário. Efeitos e entidades possuem campos próprios.

## Divergências e lacunas

* A [distribuição secundária](https://royaleapi.github.io/cr-api-data/json/cards.json)
  cobre 109 IDs oficiais por junção. Goblin Hut aparece com custo 5 contra 4
  na API e na [tabela](https://liquipedia.net/clashroyale/Goblin_Hut).
  O catálogo mantém 4 para compatibilidade. O alerta permanece. A antiga
  classificação de Furnace como construção também exige cuidado após a
  [reformulação](https://supercell.com/en/games/clashroyale/blog/release-notes/new-season-fired-up/).
* A [tabela de P.E.K.K.A](https://liquipedia.net/clashroyale/P.E.K.K.A.)
  traz dano 816 e vida 3760. A [nota de dezembro](https://supercell.com/en/games/clashroyale/blog/release-notes/december-2026-balance-changes/)
  indica 842 → 867 e 3760 → 3891 no nível 11. A vida coincide com o estado anterior.
  A origem da diferença no dano inicial segue aberta. A mesma nota remove
  o bônus de cadência das auxiliares da Archer Queen em 16/12. Preservamos
  a descrição histórica e a exceção de slots.
* [Bats](https://liquipedia.net/clashroyale/Bats) publica 62 DPS contra
  81 ÷ 1,2 = 67,5 nominais. [Minions](https://liquipedia.net/clashroyale/Minions)
  e as duas fichas de [Minion Horde](https://liquipedia.net/clashroyale/Minion_Horde)
  registram 97 contra 107 ÷ 1,2 ≈ 89,17. A discrepância evoluída vem da
  herança. O alerta usa tolerância de 1 DPS para arredondamento. Aquisição,
  interrupções, projéteis e mudança de alvo podem alterar o dano efetivo.
  Não houve medição em partida.
* Restam três fichas com campos fundamentais desconhecidos além do conflito
  de custo. A [descrição de Minion Giant](https://supercell.com/en/games/clashroyale/blog/release-notes/new-season-minion-academy/)
  confirma voo e alvo estrutural, mas não estabelece o padrão de dano aqui.
  Faltam contagem primária de Skeleton Barrel evoluído e contagem primária
  e padrão de ataque de Archer Queen evoluída. As cargas e auxiliares são
  registradas separadamente. Todos os ciclos têm leitura publicada. Os custos
  manuais de Mighty Miner e da Queen evoluída seguem sem leitura adotada.
  O [lançamento de Mighty Miner](https://supercell.com/en/games/clashroyale/blog/release-notes/the-miner-update-info-2/)
  publicou 2 de elixir em 2022. É uma referência histórica sem confirmação atual.
* O [registro](../knowledge/2026-12-25/sources.json) contém 219 referências
  e 214 URLs distintas. A auditoria conta vínculos por fonte e período,
  excluindo regras gerais. Há vínculos de 08/12 em 18 fichas e de 16/12 em
  duas. Todas também possuem alguma fonte sem período estabelecido.
  Uma data de consulta não certifica vigência. Descrições comunitárias,
  interpretações e hipóteses não receberam confirmação oficial integral.
  As [revisões](../knowledge/2026-12-25/revisions.json) separam segundos,
  quadrados e pontos de vida. Velocidade é índice da fonte. Níveis máximos
  da API não servem de conversor. Não interpolamos outros níveis.

## Consistência e independência

A leitura de `played` com SQLite `mode=ro` e `query_only` encontrou 98 IDs
pessoais e 128 populacionais. Nenhum erro de ID, nome, custo ou separação
principal/torre. A variante populacional `unknown-3` continua aberta para
Giant, Knight, Musketeer, Valkyrie e Wizard. Não contar essas ocorrências
como evolução ou herói confirmado. Slot permitido, forma equipada, ciclo pronto
e habilidade usada são informações diferentes. A regra padrão de um uso
manual contém exceção para Boss Bandit. Outros modos requerem revisão.

A consulta pessoal agrupou apenas cartas, formas e torre da equipe por
partida. As oito configurações distintas têm Tower Princess e Minion Horde
evoluída. Todas as fichas resolveram. Exemplos de variação incluem Tesla,
Bomb Tower e Mortar, além de Dart Goblin ou Goblin Gang. Não consultamos
resultados, taxas, rankings ou frequências para classificar cartas.
A coleta e seus arquivos de serviço permaneceram intactos.

Os 11 exemplos no [auditor](../research/phase4b.py) verificam oito IDs e
um atributo semântico por composição. São cenários ilustrativos. Swarm e
bait exercitam área compartilhada e disputa de resposta. Beatdown e air
beatdown cobrem absorção e voo. Cycle e spell cycle distinguem rotação e
dano incremental. Siege testa alcance de cerco, bridge spam testa pressão,
control testa área, split testa divisão e o híbrido Mortar/Miner testa
objetivos sobrepostos. Os exemplos não validam eficácia ou legalidade de
todas as combinações de slots.

**Horda.** A base representa seis corpos aéreos com foco possível em terra
ou ar. Uma área letal pode remover vários de uma vez. A [Supercell](https://supercell.com/en/games/clashroyale/blog/news/new-season-balloon-festival/)
descreve a proteção após dano. A [leitura secundária](https://royaleapi.com/blog/minion-horde-evolution-april-2026?lang=en)
detalha a janela individual de três segundos após o primeiro golpe não letal.
Um golpe letal inicial e ondas espaçadas são cenários distintos. O sobrevivente
pode ficar protegido e atacar mais devagar, enquanto um vizinho ainda não
atingido continua exposto. Os percentuais de redução não foram convertidos
em intervalos. A forma normal é um controle semântico dos exemplos, sem
evidência pessoal de uso nessas oito configurações.

## Decisão para a Phase 5

A [taxonomia](../knowledge/2026-12-25/taxonomy.json) reúne 20 papéis e 11
riscos. É viável comparar responsabilidades defensivas por alvo, localizar
concentração em uma única carta, agrupar exposição a área, interrupção e
deslocamento, separar pressão autônoma de escolta e examinar dependência
de posição, sequência, ciclo e ativação. A hipótese de remoção mais barata
é seletiva. A ausência de rótulo não demonstra segurança econômica.

**Bloqueios reais** são a forma ambígua para comparações entre variantes,
o estado de habilidade para prometer uma defesa disponível e a ausência
de níveis e tempos compatíveis para afirmar letalidade, saldo de elixir
ou dano simultâneo real. Os filhos locais ainda precisam de normalização
antes de simular cadeias de invocação. Várias condições estão em texto.
A união de papéis pode conter estados mutuamente exclusivos, como a
[Tombstone sacrificada para gerar Tomb Queen](https://supercell.com/en/games/clashroyale/blog/release-notes/june-update-2026/).

**Lacunas aceitáveis inicialmente** incluem DPS exato, alcance fino,
cooldowns automáticos e duração de efeitos quando a pergunta só exige
identificar uma capacidade potencial. Recomendo iniciar por responsabilidades
e riscos compartilhados, manter desconhecido como estado próprio, separar
janelas de ativação e exigir evidência por período antes de comparar números.
Fixar os critérios antes de consultar qualquer resultado futuro.

A versão usa [JSON Schema Draft 2020-12](../knowledge/2026-12-25/schema.json).
O SHA-256 do manifesto é
`f5be3b5b01e6167bb952589d981ee01cb600318b7a8ffdfcf6b3b2241ae78aa3`.
O leitor verifica o manifesto e cada arquivo. Correções exigem outra versão.
O [contrato](../knowledge/README.md) descreve a reprodução e a herança.
