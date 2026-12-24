# Fase 4 — Base de cartas e taxonomia funcional

## Resultado de 24 de dezembro de 2026

A [versão do piloto](../knowledge/2026-12-24/pilot.json) cobre as 20 cartas
solicitadas e mais duas escolhidas para testar limites do modelo. Archer Queen
combina a raridade de campeão com uma evolução. Tower Princess ocupa o espaço
de tropa de torre. Há 37 fichas em 22 cartas, contando 12 evoluções e três
heróis. As outras 106 cartas têm apenas inventário e tipo.

A consulta autenticada a [GET /cards](https://api.clashroyale.com/v1/cards)
retornou 124 itens principais e quatro de suporte. O [catálogo](../knowledge/2026-12-24/catalog.json)
preserva os campos públicos relevantes. A classificação por tipo reuniu 91 tropas,
12 construções, 21 feitiços e quatro tropas de torre. Nove registros têm raridade
de campeão. Mirror e as quatro tropas de torre vieram sem custo de elixir.
O valor permanece ausente.

As chaves de imagens indicaram 46 evoluções e 18 heróis. Knight, Giant, Valkyrie,
Musketeer e Wizard apresentaram ambos os sinais. A soma dos indicadores de evolução
(1) e herói (2) coincidiu com maxEvolutionLevel no recorte. Essa regularidade
serve para detectar mudanças no contrato. Ela não identifica a forma equipada.
A consulta somente de leitura aos bancos encontrou correspondência de ID e nome
para as 98 cartas distintas pessoais e as 128 populacionais. Cinco cartas
apresentaram a variante populacional ambígua unknown-3. Nenhuma foi reclassificada.
Não consultei vitórias, derrotas ou taxas de uso para atribuir papéis.

## Como interpretar as evidências

O [registro de fontes](../knowledge/2026-12-24/sources.json) tem 66 entradas,
incluindo referências distintas a mudanças na mesma página. O instantâneo oficial
verifica a identidade e os metadados naquela consulta. Para os tipos, foi possível
cruzar IDs com a [distribuição pública da RoyaleAPI](https://royaleapi.github.io/cr-api-data/json/cards.json)
e revisar exceções como a [mudança da Furnace](https://supercell.com/en/games/clashroyale/blog/release-notes/new-season-fired-up/).
A distribuição complementar de estatísticas tinha lacunas e divergências de
alcance. Evitei importá-la em bloco.

As tabelas comunitárias são leituras secundárias no nível exibido 11. O período
de balanceamento permanece desconhecido quando não há uma data sustentada pela
fonte. Uma data de consulta recente não torna o valor atual. Minion Horde e
[Fireball](https://liquipedia.net/clashroyale/Fireball) incluem amostras dos níveis
10 e 12 para testar a representação sem assumir uma curva universal de progressão.

O [schema](../knowledge/schema.json) valida o documento reunido. Cada forma
declara quais propriedades herda. A consulta resolvida devolve a fonte da base,
a fonte da forma e eventuais fontes específicas por efeito. Mecânicas ficam
separadas das [regras](../knowledge/2026-12-24/rules.json) de modalidade e dos
papéis interpretativos. Os rótulos são hipóteses de uso contextual, com justificativa.
Previsões a testar ficam em hipóteses explícitas. O [contrato técnico](../knowledge/README.md)
explica as unidades, as conversões e a atualização por versões.

### Cobertura por ficha

| Campo ou grupo | Fichas de 37 |
|---|---:|
| Alvos primários | 37 |
| Padrão de dano | 36 |
| Mobilidade / dano por componente | 29 cada |
| Alcance | 27 |
| Vida | 26 |
| Implantação | 25 |
| Quantidade de unidades | 24 |
| Intervalo / velocidade | 22 cada |
| Raio principal | 11 |
| Entidades secundárias / duração de efeito | 8 cada |
| Dano específico a torres no objeto principal | 5 |
| Custo de habilidade | 4 |
| Dano de morte / primeiro ataque | 3 cada |
| Hipótese explícita | 2 |
| Recarga automática | 1 |

A contagem inclui herança explícita. Um feitiço sem vida e uma tropa com vida
desconhecida podem ficar fora do mesmo numerador. Portanto, a tabela mede presença
de campos. A exportação separa os parâmetros dos efeitos para evitar somar, por
exemplo, o dano de uma onda ao dano do ataque principal.

### Decisões sobre a taxonomia

Os [17 papéis e nove riscos](../knowledge/2026-12-24/taxonomy.json) permitem
sobreposição nos eixos ofensivo, defensivo, econômico e tático. Defesa aérea é
parcialmente verificável pelos alvos. A capacidade de deter uma ameaça aérea
depende também de alcance, tempo e sobrevivência. Por isso, receber o primeiro
atributo não garante o segundo. Controle de área e controle de enxames foram
mantidos separados. Deslocar uma unidade pode restringir espaço sem eliminá-la.
Ciclagem descreve baixo comprometimento de recursos. Troca positiva, geração de
elixir e pressão independente exigem evidência própria. O piloto não permite
generalizar uma economia de elixir por interação.

O [Golem](https://liquipedia.net/clashroyale/Golem) ilustra a separação entre ataque,
explosão e dois Golemites. O [Hunter](https://liquipedia.net/clashroyale/Hunter)
tem dez projéteis de 84 na referência. O total de 840 exige que todos acertem.
Para [Arrows](https://liquipedia.net/clashroyale/Arrows), três ondas de 122 dão
366 e três de 31 dão 93 contra torres. São cálculos condicionais.

Os [espaços especiais](https://support.supercell.com/clash-royale/en/articles/cards-and-decks-6.html)
e os [ciclos](https://support.supercell.com/clash-royale/en/articles/card-evolution-8.html)
foram delimitados ao contexto padrão. A [mudança de agosto](https://supercell.com/en/games/clashroyale/blog/news/final-august-balance-changes-826/)
restringiu o uso manual, com exceção de Boss Bandit. O intervalo da rede automática
do Hunter evoluído é um atributo distinto. A [evolução da Archer Queen](https://supercell.com/en/games/clashroyale/blog/release-notes/new-season-fight-the-holiday-spirit/)
tem uma regra própria de espaços. O [ajuste de dezembro](https://supercell.com/en/games/clashroyale/blog/release-notes/december-2026-balance-changes/)
retirou o aumento de cadência das arqueiras auxiliares. A descrição de lançamento
foi mantida como histórica. Não extrapole essas regras para desafios especiais.

## Caso de estudo — Minion Horde

**Propriedades.** A carta 26000022 custa cinco de elixir. A [tabela da forma normal](https://liquipedia.net/clashroyale/Minion_Horde)
descreve seis atacantes aéreos de alvo individual que atingem terra e ar. No
nível 11, cada um tem 230 de vida, 107 de dano, intervalo de 1,2 s e alcance de
2,5 quadrados. A tabela também publica 97 DPS. A divisão de 107 por 1,2 resulta
em **89,17 DPS nominais por unidade**. Preservamos o conflito. A [nota de fevereiro](https://supercell.com/en/games/clashroyale/blog/news/february-balance-changes-26/)
registra uma mudança de intervalo para Minions. Isso não confirma o DPS da Horde
na versão em uso.

**Mecânica.** A [Supercell](https://supercell.com/en/games/clashroyale/blog/news/new-season-balloon-festival/)
descreve proteção e invisibilidade após dano, com redução de velocidade e cadência.
A [RoyaleAPI](https://royaleapi.com/blog/minion-horde-evolution-april-2026?lang=en)
e a [ficha evoluída](https://liquipedia.net/clashroyale/Minion_Horde_Evolution)
detalham um ciclo e uma janela de três segundos após o primeiro golpe não letal
por unidade. O gatilho pertence ao sobrevivente atingido. Seria incorreto
atribuir imunidade inicial às seis unidades. As reduções publicadas de 33% e
50% ficam como percentuais de movimento e ataque, sem converter automaticamente
o último em intervalo de ataque.

**Interpretação.** Vários atacantes podem concentrar dano defensivo e os
sobreviventes podem acompanhar um contra-ataque. O agrupamento expõe várias
unidades à mesma área. A capacidade de atacar alvos terrestres e aéreos é um
dado mecânico. A possibilidade de servir de isca, oferecer suporte ou sofrer
com um feitiço depende da situação.

**Hipóteses testáveis.** Mantidos os níveis e a exposição, variar o espaçamento
pode alterar a fração de sobreviventes. Na evolução, um primeiro impacto não
letal pode aumentar a sobrevivência e atrasar a entrega de dano. Para avaliar
essas hipóteses seriam necessários posição, instante e ordem dos impactos,
vida por unidade, estados ativos e tempo até o próximo ataque. O battlelog
não reconstrói essa sequência. Nenhuma das duas previsões está validada.

## Validação e expansão

A suíte passou em 70 testes. Foram exercitados os seis comandos, a seleção de
versão e a exportação offline. Os hashes SHA-256 dos bancos pessoal e populacional
permaneceram iguais. Os arquivos locais reproduzíveis ficam em
`exports/knowledge/` com o documento `knowledge.json`, a cobertura `coverage.json`,
a consulta `minion-horde.json`, o piloto `cards.json` e a taxonomia `roles.json`.
Os comandos estão no [README](../README.md#phase-4--offline-card-knowledge).

A próxima rodada deve revisar os conflitos numéricos e separar explicitamente
campos inaplicáveis de campos ainda sem fonte. Em seguida, ampliar em lotes
com custo variável, múltiplos estados, geração de elixir e outras tropas de
torre. Cada lote precisa de revisão de fontes por forma, teste de regressão e
comparação com a versão anterior. Convém congelar a taxonomia antes de abrir
os resultados do benchmark populacional. Assim a validação futura poderá medir
o que a classificação antecipou sem incorporar os próprios resultados usados
para avaliá-la.
