# Contrato estrutural 1.0.0

A execução usa Python, as dependências de requirements-knowledge.txt e a
[base de 25/12/2026](../../knowledge/2026-12-25/SHA256SUMS). A data delimita a
leitura das regras. Não garante que todas as medições tenham a mesma vigência.

## Entrada

Salve o exemplo sintético como deck.json. Os nomes oficiais são exatos.

```json
{
  "release": "2026-12-25",
  "mode": "standard_deck",
  "tower": "Tower Princess",
  "cards": ["Minion Horde", "Miner", "Mortar", "Goblin Gang", "Bats", "Spear Goblins", "Fireball", "The Log"],
  "forms": {"Minion Horde": "evolution"},
  "strategy": "reactive_bait",
  "required_cards": ["Minion Horde"],
  "required_forms": [{"card": "Minion Horde", "form": "evolution"}],
  "excluded_cards": ["Tesla"],
  "acceptable_risks": ["distraction"],
  "priority_threats": ["shared_spell", "cheap_swarm_neutralization"]
}
```

Os quatro primeiros campos são obrigatórios. Omitir uma forma declara base.
Se informado, period precisa coincidir com release. Outra modalidade, forma
ambígua, chave duplicada ou período sem regra impede o laudo. Enumeramos as
atribuições de slots permitidas, incluindo campeões e a fusão da Archer Queen.
Pressupomos espaços desbloqueados. A legalidade não confirma propriedade.

`structural rules` lista os planos, objetivos compostos e limites manuais.
`objectives` substitui os padrões do plano, inclusive com lista vazia.
Aceita os objetivos compostos, papéis da taxonomia e identificadores de
capacidades reconhecidos. Um plano livre sem objetivos fica sem prioridades
intrínsecas. Sem plano, os sinais de cerco, isca, divisão, escolta, pressão
independente e ciclo documentados sugerem objetivos provisórios. A intenção
real continua desconhecida. Aceitar o ID de uma ameaça registra uma decisão
sem apagar a exposição. Texto livre permanece em unmapped_acceptances. Não
estendemos tolerância ofensiva a perdas defensivas. Ausência de um papel
não recebe penalidade.

## Leitura de um laudo

1. Em scenarios, escolha threat e objective. Consulte threat_catalog para a
   condição, o corte e o mínimo. Os objetivos de um cenário são sondas
   separadas. Perder uma delas não implica perder a partida. required indica
   alinhamento com o perfil. priority reflete apenas a seleção explícita.
2. Leia compromised e mitigations. Cada rota traz cards, requires, regra e
   custo nominal de implantação. baseline_dependencies vale para todas as
   jogadas. Em cards procure o nome, o ID, facts e states por forma. Siga
   source, parameter_source e os eventos até o [registro](../../knowledge/2026-12-25/sources.json).
   Para síntese funcional consulte a [taxonomia](../../knowledge/2026-12-25/taxonomy.json).
   As fontes documentam os componentes. A combinação é uma regra local.
3. C1 separa capacidade de mirar de capacidade de deter. air e ground só
   incluem tropas e construções com alvo primário explícito, inclusive
   atacantes breves. partial_air usa a descrição de lanceiros, atiradoras,
   doutor, estado montado ou alvo secundário. air_spell é intervenção
   potencial. A torre preexistente e essas intervenções não contam como
   cartas de campo intercambiáveis. heavy_ground exige também heavy_defense.
4. C2 usa a base como referência entre ativações. Os nomes com prefixo
   identificam estados e efeitos, inclusive desacelerações adversas.
   Os gatilhos individuais estão nos eventos. Nunca some esses efeitos
   como ativos em paralelo. activation_gap testa perda das rotas especiais.
   Não calculamos o instante do ciclo. Os cortes usuais testam a base.
5. D1 exige todas as peças de uma rota. A pressão apoiada busca um tanque
   para suporte, tela ou absorção, e suporte nos outros casos. É uma
   aproximação. support vazio para uma carta indica parceiro não identificado.
   support_cycles enumera dependências recíprocas possíveis, sem provar
   impasse. single_points é a interseção de cartas de todas as rotas de uma
   capacidade. concentration restringe a leitura aos objetivos essenciais.
6. S1 testa compatibilidade de alvos. S2 cruza papéis, exposição e condições.
   S3 exige duas ameaças de isca com exposição a feitiço e pressão independente
   ou sobreviventes de contra-ataque. A ordem importa. É preciso verificar se
   o mesmo feitiço responde a ambas e se a segunda chega antes da reposição.
7. E1 usa cinco como limiar descritivo de investimento alto. O total é o
   custo de jogar cada carta uma vez, sem habilidades. Valor variável ou
   conflitante anula a soma afetada. Custos de ativação ficam separados.
   A hipótese de remoção barata vem de cheap_removal. Não há saldo calculado.

## Método e limites

Adaptamos a sequência de decomposição, ameaças, respostas e revisão do
[OWASP](https://cheatsheetseries.owasp.org/cheatsheets/Threat_Modeling_Cheat_Sheet.html).
A ficha de falha usa FMEA qualitativa, sem multiplicar ocorrência,
detectabilidade e severidade. A [árvore de falhas da NASA](https://s3vi.ndc.nasa.gov/ssri-kb/static/resources/Fault%20Tree%20Handbook_NASA.pdf)
inspira a lógica E dentro da rota e OU entre alternativas. A falha combinada
exige exposição a remoção barata e a interrupção de construção na mesma
capacidade. Não há busca exaustiva de combinações adversárias.

F1 remove rotas tocadas pelo corte. one enumera cada peça separadamente.
swarm deriva de cheap_removal, building do tipo e os demais rótulos de
exposição da taxonomia. gated atua sobre rotas de ativação. Sem corte
aplicável, no_matching_cut não certifica segurança. Demandas diretas sem
rota são Unknown. O mínimo é uma rota, ou duas na defesa dividida.
A resiliência é testada pela quantidade máxima de rotas sem cartas em
comum, calculada por programação dinâmica sobre subconjuntos das oito
cartas. Um risco presente em alguma peça de cada rota é exposição comum.
A ausência de rótulo não prova imunidade.

Os critérios exatos estão em RULES de [catalog.py](catalog.py). Perda total
significa ficar abaixo do mínimo. A frequência permanece Unknown. Low mede
folga estrutural na sonda, sem inferência probabilística. O vetor separa
dimensões para análise multicritério. No comparador cada par corresponde
à referência e à alternativa. null pode indicar campo ausente ou custo
incerto. Para Pareto será preciso fixar objetivos comparáveis, definir a
direção desejada de cada eixo e tratar desconhecidos como incomparáveis.

## Reprodução e manutenção

O hash SHA-256 cobre um objeto JSON ordenado por nome com os SHA-256 dos
arquivos Python deste pacote, cases.json, METHOD.md, knowledge.py, profiles.py
e SHA256SUMS da base. Use json.dumps com sort_keys=True e separadores padrão.
O valor em v1.sha256 é conferido na carga da CLI. A base tem validação
independente de todos os arquivos. Preserve o pacote e os leitores antigos
no Git. Publique alterações em nova versão com novo manifesto e testes.
O hash detecta deriva local e não autentica autoria.

Os onze casos públicos reproduzem apenas as listas da Phase 4B. A CLI não
importa os auditores, não abre SQLite e não recebe resultados no contrato.
Para casos privados, passe arquivos JSON de composição a report repetindo
--deck. Mantenha as saídas em exports/. O relatório reduzido aponta para
entradas reproduzíveis com analyze, que contém a trilha completa.
