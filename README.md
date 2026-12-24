# Clash Royale Stats

Local Python 3.12+ CLI for a single player per SQLite database. No runtime packages
or background processes required. Run from the repository root on Linux.

## Offline start

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install pytest  # tests only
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
