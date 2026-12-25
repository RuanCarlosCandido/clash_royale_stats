# Phase 7A — preservar a Horda para defender

A hipótese com maior interesse para testar a falha combinada é **P8 com Inferno Dragon e Princess**. O motor identifica duas respostas aéreas mesmo após retirar a Horda e a Tesla. Também restam duas sob o corte de feitiço compartilhado. Os dois cenários são separados. Nenhum teste garante que haverá elixir ou uma carta disponível.

## Quatro hipóteses selecionadas

Todos usam Tower Princess e Minion Horde Evolution. Evo indica evolução equipada, Hero indica herói equipado e as demais cartas usam a forma básica. Nenhum campeão. A ordem das cartas é irrelevante. A coluna de rotas mostra alternativas disjuntas por função na ordem aérea, terrestre, defesa pesada, pressão independente e bait. Uma carta pode aparecer em várias funções.

| Caso | Composição completa | Média | Rotas |
|---|---|---:|---|
| A · criação livre | Minion Horde Evo, Princess Evo, Hunter, Mini P.E.K.K.A, Poison, Skeleton Barrel, Spear Goblins, Suspicious Bush | 3,375 | 4 / 5 / 3 / 4 / 2 |
| B · criação livre | Minion Horde Evo, Princess Evo, Dark Prince Hero, Bandit, Mini P.E.K.K.A, Poison, Skeleton Barrel, Suspicious Bush | 3,5 | 2 / 5 / 2 / 6 / 2 |
| C · P7 | Minion Horde Evo, Skeleton Barrel Evo, Mini P.E.K.K.A Hero, Barbarian Barrel, Dart Goblin, Miner, Princess, Tesla | 3,375 | 4 / 6 / 2 / 4 / 2 |
| D · P8 | Minion Horde Evo, Skeleton Barrel Evo, Valkyrie Hero, Barbarian Barrel, Fireball, Inferno Dragon, Princess, Tesla | 3,625 | 4 / 5 / 2 / 3 / 1 |

**A · redundância pesada e custo.** Hunter e Mini P.E.K.K.A dividem a defesa pesada com a Horda. Contra remoção barata restam três rotas aéreas. Sob feitiço compartilhado sobra apenas Hunter, com residual moderado. Princess pode atrair a resposta antes de Skeleton Barrel. A ausência de construção impede o teste combinado do motor. Não se pode concluir que o deck suporte toda falha simultânea.

**B · limite da pressão.** Bandit e Dark Prince elevam a seis as fontes independentes registradas. Princess e Skeleton Barrel oferecem bait sem comprometer a Horda. A defesa aérea depende de Princess e Horda, ambas expostas ao corte por feitiço. O residual é crítico, sem alternativa aérea completa nesse cenário. Mini P.E.K.K.A ainda cobre defesa pesada. Incluído para mostrar o custo defensivo da pressão. Também não há corte combinado aplicável.

**C · P7 com segunda defesa pesada.** Saem Valkyrie Hero e Fireball. Entram Mini P.E.K.K.A Hero e Princess. P7 tinha 3 / 5 / 1 / 4 / 1 e média 3,5. A defesa pesada deixa de depender exclusivamente da Horda. O residual contra remoção barata nessa função passa de crítico a moderado. Dart Goblin e Princess permitem tentar bait enquanto a Horda fica na mão. Se Horda e Tesla caírem, esses dois continuam cobrindo o ar, mas compartilham exposição a feitiços. No corte por feitiço resta apenas Tesla. Perde-se Fireball e sua opção de dano direto.

**D · P8 e falha combinada.** Saem Goblin Gang e Miner. Entram Inferno Dragon e Princess. P8 tinha 2 / 4 / 1 / 3 / 1 e média 3,5. O corte combinado aéreo passa de crítico a baixo. Princess e Inferno Dragon ficam disponíveis no modelo. Contra feitiço compartilhado ficam Tesla e Inferno Dragon. A defesa pesada ainda depende de Inferno Dragon se a Horda for removida, com residual moderado. Princess e Skeleton Barrel tornam possível o bait sem a Horda pela primeira vez nessa comparação. Perde-se a rota de Miner. As três fontes independentes registradas são Princess, Fireball e Skeleton Barrel.

Os quatro cobrem os cinco objetivos expandidos e não têm carta única indispensável antes dos cortes. Há uma janela disjunta de bait sem Horda em cada um. A segunda janela de A, B e C na tabela usa a Horda. A hipótese exige que o mesmo feitiço seja eficaz, que o adversário o gaste e que a segunda ameaça chegue antes do retorno. A baixa sobrevivência ofensiva da Horda é tolerada. Não se exige contra-ataque dela.

A seleção interpretativa usa os finalistas 4 e 3 da [geração livre](phase7a-new.json), 1 de [P7](phase7a-P7.json) e 2 de [P8](phase7a-P8.json). Todos vieram da busca orientada. Priorizamos contrastes entre riscos, economia e pressão e uma opção por composição inicial. A escolha é posterior à busca e não representa uma ordenação universal.

## Experimento

Seed 71, custo médio até 4, até duas mudanças nos refinamentos. Esses parâmetros e as cinco ameaças do [estudo](../experiments/minion-horde.json) são escolhas experimentais. Os espaços estimados são 182.691.587.666 configurações livres, 152.909 alternativas a P7 e 153.443 a P8. As fronteiras conjuntas amostradas têm 80, 38 e 45 pontos, respectivamente, incluindo empates.

Cada linha consumiu 300 avaliações distintas. Tempo de busca local em segundos, excluindo carga, contagem do espaço, análise inicial e exportação. Diversidade medida por conjuntos distintos de oito nomes e cartas distintas vistas. As quatro últimas colunas são médias sobre todos os avaliados. Reserva mede o número de objetivos com duas ou mais rotas. Defesa mede o mínimo entre as três funções defensivas. Bait e pressão excluem rotas com Horda.

| Caso | Busca | s | Conjuntos | Cartas | Reserva | Defesa | Bait | Pressão |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Livre | Aleatória | 0,978 | 300 | 121 | 3,077 | 1,617 | 0,030 | 1,930 |
| Livre | Beam | 1,058 | 297 | 114 | 3,730 | 1,627 | 0,603 | 3,607 |
| P7 | Aleatória | 1,009 | 292 | 112 | 3,157 | 1,140 | 0,690 | 3,643 |
| P7 | Beam | 1,051 | 296 | 109 | 3,513 | 1,470 | 0,780 | 3,913 |
| P8 | Aleatória | 0,935 | 292 | 113 | 3,043 | 1,150 | 0,027 | 2,820 |
| P8 | Beam | 0,972 | 297 | 111 | 3,280 | 1,387 | 0,277 | 3,067 |

O ganho livre foi de 0,573 janela de bait e 1,677 fonte de pressão por deck. O mínimo defensivo mudou apenas 0,010. Nos refinamentos o mínimo aumentou 0,330 e 0,237. A busca orientada visitou menos cartas distintas nas três comparações. Em P7 a cobertura média caiu de 5 para 4,987. Uma seed, propostas correlacionadas, filtragem posterior e orçamento pequeno limitam a generalização. A repetição reproduziu os três JSONs exceto pelos tempos. Nenhuma dessas medidas estima vitória.

## Limitações do motor congelado

- A Horda exige ciclo 1 e a segunda evolução ciclo 2. O uso manual dos heróis depende de disponibilidade e custa 3 em B e D e 1 em C, fora da média. O motor registra condições especiais separadamente das rotas básicas. Não mede ganho marginal de cada evolução.
- A etiqueta solo_pressure não é uma ameaça F1. Sua aceitação aparece sem mapeamento. A reserva operacionaliza o objetivo sem presumir sobrevivência. O motor não simula uma política de guardar cartas.
- Pressão inclui feitiços. Rótulos compartilhados não comprovam letalidade. Ausência de alvo incerto nos quatro não resolve alcance, rotação, frequência, comportamento adversário ou custo real de sequências. As contagens de rotas não garantem execução simultânea.
- O estudo utiliza exclusivamente composições, motor v1.0.0 e conhecimento de 2026-12-25. Nenhuma partida, classificação ou evidência confirmatória alimentou a busca. O protocolo 6A e a coleta permanecem independentes.
