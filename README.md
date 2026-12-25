# Clash Royale Stats

Local Python 3.12+ CLI for a single player per SQLite database. No core runtime packages
or background processes required. Run from the repository root on Linux.

## Offline start

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install pytest -r requirements-lab.txt -r requirements-knowledge.txt  # full test suite
python -m pytest -q
python -m clash_royale_stats import-json --profile ~/profile.json --battles ~/battles.json
python -m clash_royale_stats summary
```

Use a profile object and the corresponding battlelog array. Files are read only.
The database defaults to ./stats.sqlite. Use the global option
`--db other.sqlite` before a command to isolate players. A repeat import of the
same files should add zero battles. Back up the database while collection is idle.

## Online collection

Copy .env.example to .env, restrict permissions with `chmod 600 .env`, and edit
it locally. Use a quoted player tag, including the leading #, and the key for
your public IP. Only use a trusted HTTPS base URL as it receives the bearer token.
The CLI reads environment variables directly. Load your own trusted file in Bash or zsh.

```bash
set -a
source .env
set +a
python -m clash_royale_stats sync
```

Sync fetches /players/{encodedTag}, its /battlelog and /cards. No redirects.
Each request has a 12-second socket timeout and at most three attempts on
transport failures, invalid JSON, 408, 429, 500, 502, 503 or 504. Backoff is
1 then 2 seconds unless Retry-After specifies seconds or an HTTP date. Delays
above 60 seconds abort this run. Check the IP allowlist and token on 403.
Errors exit nonzero on stderr. A failed fetch leaves the previous dataset intact.

## Reports

```bash
python -m clash_royale_stats decks
python -m clash_royale_stats battles --limit 30
python -m clash_royale_stats matchups --min-samples 5
python -m clash_royale_stats summary --start 2026-12-01 --end 2027-01-01
python -m clash_royale_stats decks --mode Challenge_AllCards_EventDeck_NoSet
mkdir -p exports
python -m clash_royale_stats export --format markdown > exports/report.md
python -m clash_royale_stats export --format json > exports/report.json
python -m clash_royale_stats export --format csv > exports/battles.csv
```

All reports accept --start (inclusive), --end (exclusive), --mode (exact API
name), --deck (composition ID) and --config (configuration ID). Dates use UTC
midnight. Use an explicit offset or Z for ISO timestamps, otherwise local time
applies. Copy IDs from decks or battles. The battle list limits displayed rows
only. Markdown and JSON consolidate results, opponent decks, battle IDs, notes
and overlapping experiments. CSV has one row per battle with JSON list cells.
Review free text before sharing. Reports omit player names and tags, but IDs,
events, timestamps and personal notes can still be sensitive.

Each opponent card or unordered pair counts once per battle, including across
teammates. Groups are ordered by frequency. The minimum applies to cards and
pairs only (default 3, use 1 for all). Frequency divides by all selected battles.
Share of losses divides by all selected losses. Win percentage divides wins by
known outcomes. Equal crowns count as draws. Margins are mean absolute crown
differences by outcome. Leaked values use the player and the per-battle average
of available opponents. Cost is the mean across main cards, excluding an entire
deck observation if a cost is missing. The _n columns count usable observations.
No imputation for variable-cost cards or absent HP. The primary target is 1v1.
For team battles the first participant on each side supplies team crowns.
Review unusual modes separately. Empty decks or nonstandard sizes are retained.

### Example from the initial import

The local example in exports/report.md can be regenerated above. The 30 games
in one mode yielded 12 wins, 18 losses, 0 draws (40%), with eight compositions
and eight configurations. Mean leaked elixir was 1.980 versus 3.236 (both n=30).
Skeletons appeared in 11 opposing decks with 5 wins and 6 losses for the player.
These observations cannot isolate a card's effect.

## Experiment log

Replace the shell variables with IDs from the reports. Categories are free text,
for example defense, execution, counter, tower-damage, hero, interaction or structure.

```bash
python -m clash_royale_stats experiment add trial1 --name 'Defense trial' \
  --hypothesis 'A building may reduce crown losses' --config "$CONFIG" \
  --start 2026-12-01 --end 2027-01-01 --observations 'Check air pressure'
python -m clash_royale_stats experiment add trial2 --name 'Alternate defense' \
  --hypothesis 'A cheaper cycle may help' --deck "$DECK" --previous trial1 \
  --changes 'Replace one defender' --start 2027-01-01 --end 2027-02-01
python -m clash_royale_stats experiment list
python -m clash_royale_stats note "$BATTLE" defense 'Missed placement'
```

Experiments match by period and either composition or configuration. Apply
the same filters to summary to measure a trial. Notes are manual observations.
The API supplies no play sequence, ability activations or individual card damage.

## Storage and interpretation

- api.py handles HTTP, domain.py defines identities, store.py owns schema and
  transactions, analysis.py groups normalized rows and render.py formats output.
- profiles and catalogs preserve distinct payloads by canonical JSON SHA-256
  with first receipt time. collection belongs to a profile snapshot. Offline
  catalog entries come from observed cards until the official catalog refreshes.
- battles stores the first complete JSON object per SHA-256 of UTC time, mode ID
  and sorted teams of sorted tags. This ignores card order, result and changing
  display metadata. Simultaneous identical fixtures could collide. Later corrections
  to an existing battle are ignored. No deletion when the rolling window shifts.
  Unknown JSON fields survive, whitespace and key order do not. participants
  and played store sides, seats, towers, slots and native API levels.
- Deck IDs use 20 hex digits of SHA-256 over sorted main card IDs. Configurations
  additionally include per-card battle variants, champion rarity and sorted tower
  IDs. Order and upgrade levels do not affect identity. Champion and evolution
  can coexist. Signatures describe equipped forms, not physical slot positions.
- In the inspected profile, including currentDeck, evolutionLevel can encode
  unlocked forms (1 evolution, 2 hero, 3 both). maxEvolutionLevel describes
  availability. evolutionMedium and heroMedium are icon URLs for supported forms.
  None of these alone establishes battle equipment. In the inspected battlelog,
  1 with an evolution icon and 2 with a hero icon consistently identify the
  respective form. Missing or zero is treated as base. Other combinations including
  3 are marked unknown with their numeric value. This is an empirical rule, not
  a guarantee. See the [community catalog observations](https://github.com/jthingelstad/cr-agent-api-docs/blob/main/cards.md).
  Raw values remain available for future reinterpretation.

## Optional Linux user timer

Review both sample units in systemd/ and adjust the checkout path if needed.
The service reads .env independently. To opt in manually, run

```bash
mkdir -p ~/.config/systemd/user
cp systemd/clash-royale-stats.* ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now clash-royale-stats.timer
systemctl --user list-timers clash-royale-stats.timer
journalctl --user -u clash-royale-stats.service -n 50
```

Set OnUnitInactiveSec in the installed timer to change the five-minute delay,
reload and restart the timer. A nonblocking database-specific flock also protects
manual imports and syncs. Keep the lock file in place. Failures go to the journal.
The user manager must be running. Sleep, logout or rapid play can cause gaps
that the API cannot recover. Stop scheduling with
`systemctl --user disable --now clash-royale-stats.timer`.

## Offline statistical lab (optional)

The original CLI still runs without scientific packages. Only the lab imports
NumPy for vectorized independent trials and seeded random streams, and SciPy
for incomplete beta functions, quantiles and numerical quadrature. Use Python
3.12 and the pinned environment for replay. Run from the repository root.

```bash
source .venv/bin/activate
python -m pip install -r requirements-lab.txt
python -m pytest -q
python -m clash_royale_stats simulation scenarios
python -m clash_royale_stats simulation run --scenario S2 --policy adaptive --budget 60
python -m clash_royale_stats simulation compare --budget 60 --replications 10000 --seed 42
python -m clash_royale_stats simulation report
python -m clash_royale_stats simulation compare --probabilities .42 .49 .60 --budget 40 60 --initial 2 --alpha .5 --beta .5 --floor .48 --eliminate .95 --promote .85 --cap 30 --margins .02 .03 .05
```

The simulation branch bypasses SQLite, the HTTP client and real player data.
`run` prints one JSON trace with zero-based arm IDs, binary outcomes, survivors,
a final decision (null for abstention) and posterior statistics. `compare`
writes simulation.json and simulation.md under --output (default exports/lab).
It replaces these two files. `report` rebuilds the tables from that JSON.
Use --scenario for named subsets, or --suite main (default), sensitivity,
stress or all. C1 and C2 always include one-factor variations. Keep cap at
least 6 for the sensitivity suite. Budgets are totals across all candidates.
The program holds a budget × replications noise array and several replications ×
candidates arrays in memory. Reduce replications for very large experiments.

Reproduce the published tables in a fresh directory with

```bash
python -m clash_royale_stats simulation compare --suite all --budget 20 40 60 100 200 --replications 10000 --seed 42 --output exports/replay
```

See [technical design](LAB.md), [Portuguese findings](reports/analysis.md),
[complete tables](reports/simulation.md) and [machine-readable results](reports/simulation.json).
The interpretation is specific to the published run. It is not regenerated for
arbitrary inputs. Run the original tests alone with `python -m pytest tests/test_stats.py`
when the lab is not installed.

## External data feasibility study

The one-time Phase 3A pilot is independent of the personal database and the
simulation lab. See the [Portuguese report](reports/phase3a.md), [aggregate
tables](reports/phase3a-tables.md) and [reproduction guide](research/README.md).
Private snapshots remain under the ignored data/phase3a directory.

## Population pilot (Phase 3B)

The [Portuguese field report](reports/phase3b.md) describes the initial
validation. The collector uses Python 3.12 standard library modules only.
From the project root use `.venv/bin/python` or activate the virtual environment.
The dedicated store is **data/population.sqlite**. The population branch never
uses --db or the personal API tag. Keep data/, .env and exports/ private.
The players command includes account tags. Do not publish its output.

### Start or inspect a panel

```bash
cd ~/Codebase/clash_royale_stats
source .venv/bin/activate
python -m clash_royale_stats population import-3a  # optional, local Phase 3A files only
python -m clash_royale_stats population discover
python -m clash_royale_stats population sync
python -m clash_royale_stats population status
python -m clash_royale_stats population players
python -m clash_royale_stats population audit
```

The initial import, discovery and two syncs have already been performed on
the original checkout. Re-importing the same immutable Phase 3A filenames
does not add captures or events. A new run record is normal. Old log and
repeat observations belong to legacy. Other cached responses, including
profiles, are kept in snapshots. Legacy data is excluded from default evidence.

The collector reads CLASH_ROYALE_API_KEY from the environment or a simple
.env assignment. It pins the official HTTPS host, rejects redirects and does
not send the key to other providers. Check the registered IP on 403. Keep the
key out of shell arguments and logs. Use the key's own access conditions.

### Recruitment

Edit [population.toml](population.toml). The initial 70 fixed and 30 rotating
slots are filled in shuffled order. A cycle specifies the relative number of
draws from ranking, lower-trophy clan members (under 9,000), other clan
members, observed challenge types, opponents in league 2–6 ranked contexts
and other opponents. Empty pools are skipped. Recruitment uses the discovery
run ID as a reproducible shuffle seed for its saved inputs. Each region uses
a regional Path of Legends list and a matching clan search, with clan pages
sampled across the returned score order. Country means discovery location,
not residence. Lower trophies, challenge participation and league context are
observations, not skill labels. Opponents are sampled from the canonical
opponent side of previously observed battles. This introduces network bias.

sync fills vacancies and checks rotation before polling. Fixed slots are
retained. Rotating members are replaced together once their tenure reaches
rotation_days. Candidates must not be currently enrolled. Former rotating
members can return in later cycles. Replacements are transactional. If the
pool is insufficient, the old panel remains and sync attempts to poll it,
reporting the shortfall. Increasing sizes adds slots. To shrink, reduce the
configured sizes and explicitly retire the excess accounts. Extend the lists
of regions and clan queries together if recruitment runs short. Benchmark
cycle duration and enrollment diversity before increasing to 500 or 1,000.

Optional targeted enrollment adds accounts above the baseline sizes. Supply
an observed composition ID from decks. Candidates are ranked by prior distinct
appearances with this composition. This is a deliberate selection bias.

```bash
python -m clash_royale_stats population target --deck "$DECK" --limit 2
python -m clash_royale_stats population sync
python -m clash_royale_stats population coverage --panel targeted
python -m clash_royale_stats population retire --tag "$TAG"
```

Panel labels refer to the source capture. Default population means fixed plus
rotating. A match naturally observed in the baseline can also be observed by a
targeted account. Filter membership before counting matches. Never add panel
totals together. A targeted-only event cannot supply a new baseline recruit.

### Reporting and benchmark

```bash
mkdir -p exports/population
python -m clash_royale_stats population coverage --type pathOfLegend
python -m clash_royale_stats population coverage --by-config --panel rotating
python -m clash_royale_stats population decks --min-games 10 --min-pilots 3
python -m clash_royale_stats population decks --card 'Minion Horde' --form base
python -m clash_royale_stats population decks --card 'Minion Horde' --form evolution
python -m clash_royale_stats population decks --mode Ladder --group trophies-6000-7999
python -m clash_royale_stats population coverage --type pathOfLegend --league 7 --patch dec-16-2026
python -m clash_royale_stats population benchmark > exports/population/benchmark.json
python -m clash_royale_stats population status > exports/population/status.json
python -m clash_royale_stats population audit > exports/population/audit.json
python -m clash_royale_stats population split-audit --type pathOfLegend --league 7 \
  --patch dec-16-2026 --calibration 2026-12-22 --validation 2026-12-24
```

All four analytical commands accept --start (inclusive), --end (exclusive),
--run (capture run ID), --panel, --type, --mode, --league, --group and --patch.
Use UTC dates or offset-bearing timestamps. Time filters use battle timestamps.
For decks, coverage and benchmark also use --direct for the observed owner's
side only, --deck, --config, --card (exact English name, case insensitive),
--form, --min-games and --min-pilots. Omit --form to include any form.
decks and coverage group by composition unless --by-config is requested.
benchmark always emits full configuration records. These are observed results,
not recommendations. First capture on this checkout is --run 3.

Each group is restricted to type, mode ID, league context, competitive group and
balance period. For Ladder the lower of the two starting trophy counts defines
a 2,000-trophy bin. For Path of Legends league refers to the first perspective.
Other groups remain unclassified. A composition may appear in multiple contexts.
composition_mode_count is measured before minimum sample filters, within the
selected scope. No multi-mode win rate is published.

Balance periods are resolved at query time so corrections also apply to old
records. Use disjoint [start,end) UTC dates and provide a source URL for each
entry. The supplied windows omit uncertain release days and end after the
last reviewed day. **Extend the calendar only after verifying official notes.**
Unknown periods remain searchable as --patch unknown and are split by UTC
day. Updating the calendar can change historical maturity counts. Archive
the TOML alongside any frozen benchmark.

- Eligibility requires an unconflicted 1v1 collection event with crowns, mode,
  eight leveled main cards per side and tower information. Nonstandard modes
  remain in the database. Invalid records keep a raw payload and an issue.
- games counts distinct events. appearances counts sides, including both
  sides of a mirror. The win denominator includes draws. Wilson 95% intervals
  are an iid reference only. Repeated players, repeated opponents and mirrors
  violate independence. The leave-one-pilot-out range is a sensitivity check,
  not a confidence interval. No causal interpretation is justified.
- With pilot appearance shares s, HHI is sum(s²). Its reciprocal is the number
  of equally represented pilots with that concentration. It is **not** an
  effective sample size for matches. A majority share triggers a descriptive
  flag. The 10/3, 30/5, 100/10 and 300/20 counts are nested coverage markers
  in distinct games and pilots, not significance thresholds.
- split-audit measures leakage under forward time cuts. It compares both
  players and both compositions against all earlier blocks. Sharing at least
  seven card IDs includes slot-only variants. Strict retention removes the
  entire event for either overlap. This is a diagnostic, not a validated
  training split. Freeze dates before evaluation and reserve unseen players
  and deck families prospectively.

### Operations

Each log commits separately. A single nonblocking writer lock covers discovery,
sync, import and membership changes. The SQLite application ID protects against
opening an unrelated file. Compressed raw records preserve unknown fields.
The canonical battle key is shared with Phase 1. Observations preserve repeated
and reversed views. Divergent type, selection, crowns, card levels or deck
signatures quarantine an event from the benchmark. Other metadata remains
available in compressed observations. Audit before resolving discrepancies.
Use SQLite's backup facility or copy the database with writers stopped.

Requests are serial, at least one second between starts (spacing_seconds),
25-second socket timeout, three attempts for transient failures with 2/4 s
backoff and Retry-After handling. HTTP 429 stops the run and persists a cooldown
of at least five minutes. No official quota is assumed. Authentication failures
stop immediately. A later sync polls least recently captured members first.
The oldest or missing profile snapshots are refreshed in batches of five.
Logs previously saved survive partial failures. Interrupted runs are marked
at the next writer startup. Review failures in the journal.

status returns runs, daily totals by UTC run start and cumulative counts.
Observations, duplicates and new events include legacy import. Milestones,
new pilots and compositions use only eligible fixed/rotating observations, as
currently classified. Each context crosses a threshold once. The marginal
rate divides new 10/3 crossings by new eligible panel matches and multiplies
by 1,000. A tiny denominator makes this unstable. Daily active_24h is the
number of distinct polled accounts with a match in the preceding 24 hours of
at least one capture that day. no_recent_24h does not establish inactivity.
Empty and unchanged are capture counts. Nonempty consecutive windows with
zero overlap flag possible loss, not measured missing games. gaps identifies
intervals between successful sync starts exceeding interval_hours by more than
ten minutes. Missing API events and gaps before first success cannot be counted.

### Optional systemd user timer

The timer is **not enabled by setup**. These commands assume the checkout path
shown below. The personal collector has separate units.

```bash
cd ~/Codebase/clash_royale_stats
mkdir -p ~/.config/systemd/user
cp systemd/clash-population.{service,timer} ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now clash-population.timer
systemctl --user list-timers clash-population.timer
journalctl --user -u clash-population.service -n 50 --no-pager
.venv/bin/python -m clash_royale_stats population status
```

The calendar runs every three hours UTC. Change OnCalendar in the installed
timer and interval_hours in population.toml together, then daemon-reload and
restart the timer. Persistent=true catches up once after downtime if the user
manager resumes. It cannot replay missed API windows. TimeoutStartSec is two
hours. A failed run can resume on the next trigger. The 14-day horizon is a
review point, not an automatic stop. To stop both scheduled and running work

```bash
systemctl --user disable --now clash-population.timer
systemctl --user stop clash-population.service
```

## Phase 4 — Offline card knowledge

From the repository root with the virtual environment active, run

```bash
python -m pip install -r requirements-knowledge.txt
python -m clash_royale_stats knowledge validate
python -m clash_royale_stats knowledge cards --pilot
python -m clash_royale_stats knowledge card "Minion Horde" --form evolution
python -m clash_royale_stats knowledge --release 2026-12-24 card 26000022
python -m clash_royale_stats knowledge roles
mkdir -p exports/knowledge
python -m clash_royale_stats knowledge coverage > exports/knowledge/coverage.json
python -m clash_royale_stats knowledge export > exports/knowledge/knowledge.json
```

Omit `--pilot` for the entire inventory. Omit `--form` to compare available forms.
All knowledge commands read local files only. See the [data contract](knowledge/README.md),
[JSON Schema](knowledge/schema.json) and [Portuguese pilot report](reports/phase4.md).

## Phase 4B — Frozen card knowledge

Pin the initial Phase 5 input to [2026-12-25](knowledge/2026-12-25/SHA256SUMS).
See the [interpretation and limitations](reports/phase4b.md) and
[per-form audit](reports/phase4b-coverage.json).

```bash
python -m clash_royale_stats knowledge --release 2026-12-25 validate
python -m clash_royale_stats knowledge --release 2026-12-25 card "Mirror"
python -m research.phase4b
# Optional, reads private capture and two local databases. Keep its output private.
python -m research.phase4b --local
```

## Phase 5 — Offline structural analysis

Install requirements-knowledge.txt and use the [input example and method](clash_royale_stats/structural/METHOD.md).
The default output is JSON. Every action accepts `--format markdown`.
The engine is pinned to standard decks on 2026-12-25. It never opens the
collection databases. Keep personal inputs and exports private.

```bash
python -m clash_royale_stats structural validate
python -m clash_royale_stats structural threats
python -m clash_royale_stats structural rules
python -m clash_royale_stats structural analyze --deck deck.json
python -m clash_royale_stats structural compare --deck-a deck.json --deck-b other.json
python -m clash_royale_stats structural report --format markdown
```

Repeat --deck-b for additional alternatives or add --deck to report for
each private case. See the [Portuguese study and limitations](reports/phase5.md).

## Phase 6A

[Prontidão e comandos](reports/phase6a.md) · [Protocolo registrado](clash_royale_stats/validation/protocol.md) · [Contrato técnico](clash_royale_stats/validation/README.md)

A CLI `python -m clash_royale_stats validation --help` separa avaliação estrutural cega e dados de resultados. Os relatórios de cobertura não executam validação confirmatória.

## Phase 7A — geração experimental offline

Com o ambiente da Phase 5 ativo, execute na raiz do projeto.

```bash
python -m clash_royale_stats generation generate --spec experiments/minion-horde.json
python -m clash_royale_stats generation refine --deck experiments/P7.json --spec experiments/minion-horde.json
python -m clash_royale_stats generation compare-search --json livre.json --markdown livre.md
python -m clash_royale_stats generation compare-search --deck experiments/P8.json --json p8.json
python -m clash_royale_stats generation report
```

[Resultados e riscos do estudo](reports/phase7a.md) · [Configuração](experiments/minion-horde.json). Os arquivos P7 e P8 são cópias apenas das composições da Phase 5. Para reproduzir os três JSONs use compare-search sem deck, com P7 e com P8. Report também executa ambas as buscas. Generate e refine aceitam `--method random` ou `beam` (padrão). A saída padrão é Markdown. Os caminhos de exportação são substituídos.

### Contrato e método

- Use os campos de deck estrutural da Phase 5 sem cards e forms. Forneça release 2026-12-25, mode standard_deck, tower e strategy reconhecida ou objectives explícitos. required_cards e excluded_cards são listas de nomes. Cada par card/form de required_forms fixa a presença e a forma. priority_threats e acceptable_risks usam os identificadores do catálogo estrutural. A composição inicial precisa ser legal e compatível. O contexto da especificação substitui o estratégico original.
- min_average e max_average são inclusivos. Custo desconhecido impede certificar limites explícitos. slot_limits restringe as quantidades por tipo evolution, hero e champion, sempre dentro dos slots congelados. max_changes (1 a 8, padrão 2) conta pares nome/forma novos em relação à origem. reserve lista cartas obrigatórias que podem ficar de fora das rotas ofensivas. A defesa continua contando essas cartas.
- seed inteira (0) e budget inteiro positivo (200) controlam cada busca. Até 100 propostas por unidade de orçamento no total. Rejeições e acertos de cache não consomem avaliações. Em espaços estreitos pode haver retorno parcial ou nenhuma amostra. O cache por execução usa pares nome/forma ordenados sob contexto fixo. Aumentar o orçamento reproduz o prefixo de propostas no mesmo ambiente. Não há retomada em disco.
- A contagem dinâmica agrega número de cartas, custo, demandas especiais e distância, incluindo a exceção da Archer Queen. Ignora permutações de slots e exclui a origem. A busca aleatória sorteia nomes e formas com rejeição, sem garantia de uniformidade entre decks legais. No refinamento sorteia substituições locais a partir da origem. Beam mantém até quatro representantes da fronteira, renovados após a primeira avaliação e a cada dez. Com probabilidade 0,85 altera uma carta ou forma de um representante, senão volta à proposta aleatória. O motor verifica cada candidato antes de calcular rotas.
- Pareto maximiza cobertura documentada, número de funções com alternativa disjunta, mínimo defensivo, rotas disjuntas por outro objetivo sem reserve e negativo da quantidade de cartas caras (E1). Ausência de rota conta como zero evidências documentadas, sem inferir impossibilidade. Para cada ameaça prioritária e função usa o pior residual registrado, na ordem Critical, High, Moderate, Low. Os números 0 a 3 indicam somente ordem. Aceitações retiram a ameaça da dominância e preservam o diagnóstico. Unknown, custos incertos e cortes ausentes omitem o respectivo eixo. Só há dominância com os mesmos eixos, sem piora e com ao menos uma melhora.
- A vitrine agrupa formas do mesmo conjunto de nomes. Na fronteira prefere lexicograficamente cobertura, uma janela de bait, até duas pressões independentes e funções redundantes. Prefere então distância mínima de até duas trocas dos já escolhidos, alterna foco entre defesa, bait, pressão, economia e redundância e desempata por distância e ordem de descoberta. Essas preferências de reactive bait também valem quando esses eixos aparecem em outras estratégias. Nenhum limiar estratégico elimina propostas legais. O foco indica o desempate, sem garantir máximo global.
