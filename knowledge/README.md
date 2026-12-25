# Card knowledge contract

The pilot release has seven JSON files. See the Phase 4B extension below. JSON preserves
explicit types and arrays, supports review in Git and has a standard validation
language. YAML implicit typing, deeply nested TOML and a separate SQLite import
would add work for a small read-only snapshot. No generated export is authoritative.

Use `clash_royale_stats.knowledge.load("2026-12-24")`, then `validate(data)` before
calling `inventory(data)`, `view(data, "Knight", "hero")` or `coverage(data)`.
The CLI validates before every query. Its default is the latest dated directory.
`export` assembles the original objects for [Draft 2020-12 validation](schema.json).
`card` returns a resolved view with sources and calculations. The optional
jsonschema package checks the contract and formats. Python checks cross-file
references, identity, cycles, form completeness, inheritance and DPS conflicts.
Neither process verifies the truth or freshness of a source.

## Reading a release

* **catalog** projects official metadata. The slot comes from items or supportItems.
  Asset keys signal possible forms. The observed consistency check compares
  maxEvolutionLevel with one for evolution plus two for hero. Stop and review
  new patterns. No equipment, ownership or battle state follows from this check.
  Champion is a rarity. Type comes from pilot or types, with a separate citation.
* **sources** gives retrieval date, URL, method, source tier and patch date if
  established. A patch date identifies a change, with no implied end date or
  universal validity. Null means unknown. **semantics** defines units and evidence
  states. Official inventory is verified for this snapshot. Secondary types and
  combat tables are reported. Rules are reported except explicitly unknown scope.
  Author interpretations and hypotheses belong to the dated release.
* **pilot** has one record per selected ID. The sheet source covers its type,
  local facts, cycles, level samples and spawned entities where present.
  Effects default to that source unless overridden. Corroboration may only cover
  part of a claim. A special form inherits exactly the named base facts at their
  base provenance. Other levels, mechanics, entities and interpretations require
  independent entries. An empty list indicates no recorded claims.
* **rules** separates deck construction, cycles and use limits from combat.
  Apply scope, card and form restrictions before reading an override. Historical
  rules are archival. No automatic precedence engine is provided. Clauses sharing
  a trigger may describe one event from several sources. For example Hero
  Valkyrie's dash, release cost and revised reach describe one activation.
* **taxonomy** defines overlapping offensive, defensive, tactical and economic
  roles and contextual risks. Objective means a possible win condition. Chip
  concerns incremental damage. Counterpush spans defense-to-offense transitions
  and potential reuse of elixir. Bait concerns a response, not a guaranteed trade.
  No positive exchange is inferred without an actual interaction. Air coverage,
  building targeting and multiple bodies are calculated properties. Stun, reset,
  pull, spawn, healing and other effects are separate mechanical labels. Never
  infer reset from stun alone. A risk label requires reading its rationale.
  Missing roles are unassessed. No score, outcomes or match frequencies enter here.

## Numeric interpretation

Reference tables use displayed level 11 for level-dependent values. Sampled
other_levels give exact alternative readings only for the listed fields.
Do not interpolate or convert API maxLevel to a combat level. Missing fields
may be inapplicable or unknown. Never fill them with zero. Read speed as a
source index, range in tiles and times in seconds. Damage is per unit and
component. Distinguish death bursts, summoned entities, effect clauses and
tower-specific damage. Target flags only concern the primary attack.
Nominal single-target DPS divides damage by interval, rounded to four decimals.
All-wave and all-projectile totals assume identical components and every hit
connecting. They omit acquisition, mitigation, movement, downtime and state
changes. A conflicting published DPS stays separate. Coverage counts sheets
containing a field once, including explicit inheritance. Effect counts are separate.

## Release procedure

1. Keep a private authenticated Client.cards() JSON capture under ignored data/.
   Generate a review file with
   `python -m research.catalog data/phase4-cards.json > data/catalog-review.json`.
   The projection excludes URLs, secrets and unrelated fields. Compare against the
   previous catalog before publishing.
2. Copy the previous release into a new ISO date directory. Replace its catalog,
   revise the API source date, resolve new IDs, check form signals and consult
   primary change logs. Keep original consultation dates on unrevised claims.
   Create separate source keys for different patches. Preserve older releases.
3. Update the pilot, rules, types and vocabulary together. Maintain compatibility
   with existing snapshots or retain a version-specific reader and schema before
   a breaking change. Run the pinned CLI validation and pytest for each release.
   Review missingness, units and patch conflicts manually before publication.

## Phase 4B extension (2026-12-25)

Use `load("2026-12-25")`, `validate`, then `view` to resolve forms.
The frozen schema adds two objects because pilot sheets require measured
fields, known cycles and an explicit effect vocabulary. A qualitative
description or a patch comparison cannot always meet those assumptions.
The dated schema is the contract for the frozen export. The previous export
remains valid against the root schema.

* `profiles` is keyed by official decimal ID. For pilot entries, use the pilot
  facts and independent form classifications. Other forms inherit only the
  four qualitative primary facts in `facts` plus base deployment, cost and
  context. Read these as the baseline before any activation. A delta describes
  a conditional modification or reinforcement. Read its role and condition
  together. The resolved role union indicates possible responsibilities.
  Hero Wizard's flight applies during the ability. Tomb Queen replaces
  Tombstone. Simultaneous availability cannot be inferred from the union.
* `units` counts initial primary bodies, excluding payloads, spawns and spell
  effects. A building or tower counts as one. `children` are local component
  names linked by containment to the parent and form. A familiar name never
  imports another card's stats. Pilot `entities` retain separate counts and
  measurements. `mixed` means different bodies have different targeting,
  `conditional` requires a state choice, `none` means no direct attack,
  `na` is inapplicable and `unknown` is unresolved. Missing metrics in the
  audit include cases where applicability still needs review.
* `sample` is a level 11 table from the profile source. It never passes to
  special forms. `parameter` describes cycles for evolution or elixir for
  manual activation, with its own source. Read `revisions` as dated before/after
  pairs. No automatic merge, no inference about subsequent versions. A patch
  link is evidence for the specified field only. Coverage counts distinct
  linked sheets per source and patch, excluding general rules. Links overlap.
* `pressure` classifies the base opportunity. Independent means it can threaten
  without an escort, supported means the plan relies on another unit, conditional
  requires the indicated state, none records no independent pressure hypothesis.
  Conditions name prerequisites such as a clear approach (runway), continuous
  targeting (lock), alignment (align), available allies, or a previous play.
  `direct_defense` uses primary troop targeting. `trade_hypothesis` requires
  checking enemy cost, overlap, level and survival separately.
* The manifest covers the nine data files and schema. Its own digest is pinned
  in the reader. To correct a release, create a new date directory, leave the
  old manifest intact, revise sources, schema and regression fixtures, regenerate
  the manifest in that directory with `LC_ALL=C sha256sum *.json > SHA256SUMS`
  and pin the new hash in FROZEN. Re-run audits with an explicit version.
  Preserve the reader revision in Git alongside the data for exact replay.
