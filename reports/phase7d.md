# 7D · Descoberta a partir da Horda

Experimento offline 0.1.0, sem validação empírica. Legalidade restrita ao catálogo standard_deck de 25/12/2026. O relatório 7C não estava na árvore local. Usei os requisitos do pedido e as propostas da 7B. Nenhuma leitura de partidas ou de resultados da 6B.

## Como repetir

Na raiz, com Python do projeto, use um diretório novo por execução.

```sh
python -m experiments.phase7d /tmp/horda
python -m experiments.phase7d_review /tmp/horda
python -m experiments.phase7d /tmp/dupla Miner=base Poison=base
```

O primeiro comando assume apenas Minion Horde=evolution. Argumentos substituem a âncora por nomes e formas exatas. O segundo é uma revisão exclusiva do caso Horda, com índices de linha a partir de zero. Só nessa revisão entram os decks publicados da 7B. [Resumo](phase7d-summary.json) e [finalistas](phase7d-picks.json) incluem trajetórias, condições das interações, alternativas e contrafactuais. O [inventário comprimido](phase7d-scan.jsonl.gz) contém por linha grupo com formas, mecanismos, pares com exposição comum, dependências abertas e capacidades. Para recuperar a direção e os requisitos use Discovery.edges sobre as tuplas da linha e Discovery.routes para as condições mecânicas. As amostras completas ficam no diretório de execução.

## O que foi descoberto

Com a Horda fixa, os 123 pares e 7.503 trios possíveis por nome foram todos examinados. Houve 186 e 16.121 configurações legais, respectivamente 63 e 8.618 adicionais. Contamos formas, sem multiplicar alocações equivalentes de slots ou tropas de torre. A rainha evoluída usa a regra de fusão da v1. Só conjuntos completos passam por engine.check. Nos parciais usamos capacidades, eventos, dependências e compatibilidade de slots. A enumeração cobre combinações, sem garantir que o vocabulário capture toda interação possível.

Em 153 pares e 13.671 trios configurados todos os nós ficaram conectados. Por exemplo, Horda + Canhão estende a cobertura ao ar. Isso decorre dos alvos. Já recuperar o foco adversário com o Canhão requer um atacante que possa escolhê-lo, posição e tempo favoráveis. Nos pares há 48 hipóteses de redirecionamento, 14 de interrupção para ganhar tempo e 9 de bait. As contagens se sobrepõem. Horda e Gangue juntas podem entregar duas respostas à mesma área. Separar as entradas só explora uma janela se a primeira ameaça provocar gasto e a segunda chegar antes da volta. Se o rival aceitar dano, a janela pode nunca existir.

Segundo as fichas congeladas, após um ciclo, cada sobrevivente do primeiro golpe não letal ganha individualmente proteção, invisibilidade e imunidade a efeitos por 3 s, com movimento e ataque mais lentos. Um golpe letal inicial não ativa essa proteção. Os tempos vêm da ficha revisada, sem simulação. Desviar foco pode salvar a Horda ou transferir dano indesejado à escolta. Interromper antes do primeiro golpe pode inclusive atrasar a ativação. As regras novas propõem limpar bloqueadores, interromper dano em área, prolongar a janela, combinar área especial com atração e converter sobreviventes segundo a condição do objetivo. São hipóteses sobre etiquetas, sem cálculo de alcance, dano ou mão. Uma primeira varredura aceitou feitiços como alvos de redirecionamento. Excluí esses alvos e refiz os dois braços.

## Experimento e limites

Sorteamos um mecanismo observado e depois um grupo conectado que o apresenta. Sem exigir torre atacável nesse estágio, cada expansão examina até 28 nomes aleatórios e suas formas compatíveis. Prioriza fechar uma dependência explícita de pressão assistida, senão sorteia um tipo de interação disponível e uma ocorrência. Cada prefixo permanece na trajetória até oito cartas. Núcleos podem amadurecer em qualquer passo, como o quarteto do Cemitério. A exploração acima de três é amostral, sem otimização de tamanho. O controle sorteia sete nomes sem reposição e uma configuração legal uniforme para esses nomes. Ambos sorteiam a torre e eliminam duplicatas por composição configurada e torre dentro de cada execução.

Eixos comuns a maximizar em cada amostra de 600 decks são presença de objetivo executável segundo a ficha ou chip de feitiço, cartas com algum elo, negativo de dependências abertas e quantidade de classes de alvo entre ar e chão após retirar todos os marcados cheap_removal. Esse corte é um estresse abstrato. Chip isolado pode ser insuficiente para fechar uma partida. Nenhuma recompensa pela perda da âncora. A comparação específica de cada plano abaixo avalia custo e condição da sequência fora da fronteira.

|Método e seed|Rota|Conectados|Pareto|Assinaturas|Rota sem Horda|Perdem heavy_ground|Segundos|
|---|---:|---:|---:|---:|---:|---:|---:|
|Aleatório 71|525|462|278|107|520|220|0,49|
|Aleatório 1531|507|465|247|101|503|243|0,41|
|Aleatório 9007|510|443|243|105|506|235|0,47|
|Expansão 71|588|600|506|207|585|307|2,10|
|Expansão 1531|583|600|491|201|580|338|1,82|
|Expansão 9007|591|600|496|214|589|349|1,68|

Varredura compartilhada de 1,52 s. Tempos de geração incluem gravação e excluem revisão. Ambos atingiram os 22 tipos em cada seed. Assinatura é o conjunto de condições de objetivo mais a indicação de chip, uma aproximação que infla diversidade ao misturar planos. Jaccard entre seeds de 0,47–0,49 na expansão e 0,53–0,57 no controle. O crescimento produz mais combinações e menor repetição. Conectividade é favorecida por construção. Sortear tipos superamostra condições raras como tank (199 contra 61 decks) e cartas com muitas formas ou elos têm mais oportunidades. A perda de cobertura pesada terrestre também cresce (994 contra 698), sinal de concentração funcional. O custo de sequência não inclui regeneração nem verifica a rotação.

A fronteira saturou em [1,8,0,2]. Dez das onze referências 7B também atingem esse vetor, inclusive P7 e P8. X não tem rota pelo critério usado. A triagem humana posterior entre empates priorizou diferenças de pilotagem, sequência identificável e risco explicável. Não há ranking competitivo. Por exemplo, a etiqueta parallel_pressure com feitiço não demonstra pressão simultânea, e resolve em Freeze + Miner não prova sinergia. Verificar o encadeamento em jogo é essencial.

## Quatro propostas para testar

Os links contêm os oito IDs locais. Conferir as formas e a torre manualmente, pois a importação não foi testada no cliente. Cartas sem marca especial são base, inclusive campeões. As quatro torres passaram pela legalidade para cada distribuição de formas dos finalistas. A v1 não mede o impacto da torre. Mantive as sorteadas. A Princesa oferece fogo regular, a Duquesa exige administrar munição, o Canhoneiro exige cobrir a recarga e o Chef dependeria de aliados disponíveis para aproveitar o suporte.

### 1 · Sustentar o cerco — 1531/441

**Horda Evo + Morteiro + Valquíria**. Canhoneiro. [Importar](https://link.clashroyale.com/en/?clashroyale://copyDeck?deck=26000022;27000002;26000011;26000087;28000015;27000006;26000055;26000013)

O Morteiro causa dano à distância. Valquíria limpa a aproximação terrestre e a Horda concentra dano sobre quem tenta derrubar a peça. Fênix mantém presença aérea quando a Horda sai do ciclo, Barril de Bárbaro remove tropas pequenas na linha, Tesla desvia investidas, Mega Cavaleiro Evo empurra inimigos no contato e Bombardeiro cobre grupos durante a recarga da torre.

Comece defendendo com Tesla ou Valquíria. Se a Horda sobrar, coloque Morteiro ofensivo enquanto ela ocupa a ponte. Morteiro + Valquíria custam 8, adicionar Horda do zero elevaria a 13. Evite empilhar as construções contra feitiços. Sem feitiço pesado, perder repetidamente o alvo do Morteiro compromete o fechamento. Medir disparos na torre após defesa com Horda normal e evoluída. A proteção compensa o atraso para alcançar a ponte?

### 2 · Dividir a defesa — 71/251

**Horda Evo + Canhão + Porcos Reais Evo**. Duquesa de Adagas. [Importar](https://link.clashroyale.com/en/?clashroyale://copyDeck?deck=26000022;27000000;26000059;28000008;26000040;26000011;26000042;26000055)

Canhão central atrai atacantes terrestres enquanto a Horda os cerca ou intercepta o apoio aéreo. Porcos divididos atacam as torres. Zap interrompe um ataque, Goblin com Dardo pressiona de longe, Valquíria protege contra grupos, Mago Elétrico repete interrupções e Mega Cavaleiro pune concentração numa ponte.

Use Canhão + Horda (8) apenas se o ataque justificar. Espere recuperar 5 para os Porcos. Divida quando o adversário concentrar a resposta de área em uma rota, ou concentre se ele gastar a construção. Observe o voo e a aterrissagem dos Porcos evoluídos após dois ciclos. Munição baixa e remoção simultânea de Goblin e Horda expõem a Duquesa. Registrar se a divisão força duas respostas e quanto dano entra na rota oposta enquanto a Horda está lenta.

### 3 · Abrir uma janela de contato — 1531/68

**Horda Evo + Balão Herói + Gangue de Goblins**. Princesa da Torre. [Importar](https://link.clashroyale.com/en/?clashroyale://copyDeck?deck=26000022;26000006;26000041;26000069;26000035;26000062;28000005;26000032)

Gangue distrai por terra, Horda remove o defensor exposto e Balão busca o impacto direto. Rei Esqueleto faz a linha de frente e aproveita baixas, Lenhador deixa Fúria, Arqueiro Mágico explora alinhamentos, Gelo paralisa a última defesa e Mineiro chega diretamente ao atirador ou à torre.

Sonde com Mineiro e observe a resposta aérea. Alterne Gangue e Horda para limitar perdas por área. Lance o Balão depois da defesa, com Mineiro no suporte inimigo (8 no total) ou Gelo tardio (9). A habilidade de lançar soldados próximos custa mais 2, portanto não conte com todas as opções na mesma entrada. Sem construção e sem remoção barata, um Gelo precipitado abre o contra-ataque. Medir contatos por tentativa quando a Horda acompanha o Balão versus quando é reservada. A lentidão pode deixá-lo sozinho.

### 4 · Transferir o foco para o tanque — 71/224

**Horda Evo + Cemitério + Ronin → Gigante Evo**. Chef Real. [Importar](https://link.clashroyale.com/en/?clashroyale://copyDeck?deck=26000022;28000010;26000106;26000003;26000072;26000000;28000001;26000097)

Ronin devolve golpes corpo a corpo, Horda elimina alvos pesados e o Gigante resolve a necessidade de tanque do Cemitério. A Rainha Arqueira mantém fogo aéreo à distância, Cavaleiro oferece escolta mais barata, Flechas limpam enxames e Arbusto Suspeito testa a resposta do lado oposto. O Chef pode reforçar um sobrevivente, sem garantia de atingir o Gigante.

Depois de defender, ponha Gigante na frente e espere a torre fixar nele antes de abrir o Cemitério. A trilha de Fúria após dano pode ajudar os sobreviventes se passarem por ela. Gigante + Cemitério consomem 10, Cavaleiro + Cemitério 8. Contra área persistente, sonde com Arbusto e guarde Flechas. A falta de construção dificulta redirecionar investidas. Registrar se a Horda protegida volta a atacar enquanto o Gigante ainda absorve fogo e se isso libera dano dos esqueletos.

## Quanto a Horda acrescenta

Nos quatro casos a remoção virtual conserva as rotas de torre. Nos três primeiros desaparece a etiqueta de defesa pesada terrestre, embora restem distrações ou interrupções. No quarto nenhuma das funções comuns medidas desaparece. A sobrevivência do plano e a contribuição de dano concentrado são perguntas diferentes.

|Plano|Formas legais com Horda Evo, antes das 4 torres|Substituições que preservam funções e rotas / legais|Alternativas para o slot liberado|
|---|---:|---:|---|
|Cerco|18|24/172|Morteiro, Valquíria, Tesla ou Bombardeiro|
|Divisão|21|24/171|Canhão, Zap, Goblin com Dardo, Valquíria ou Mega Cavaleiro|
|Contato|4|19/151|Lenhador|
|Cemitério|6|174/174|Rainha Arqueira ou Cavaleiro|

Cada troca altera apenas a Horda, excluindo nomes repetidos. Morcegos base preservam os rótulos comuns nos três primeiros, sem demonstrar equivalência de dano ou sobrevivência. No quarto até Arqueiras passam nesse teste. Voltar à Horda normal mantém as funções e rotas, perde a hipótese de redirecionamento nos quatro e também a de ganhar tempo com interrupção nos dois centrais. O slot poderia, por exemplo, favorecer diretamente o cerco com projéteis que transportam goblins ou o contato com Lenhador evoluído. As alternativas no JSON registram capacidades adicionais sob seus gatilhos. Não há estimativa de valor líquido ou taxa de vitória.
