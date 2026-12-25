import argparse
import json
from pathlib import Path

from . import (GOALS, PLANS, RELEASE, ROOT, RULES, THREATS, VERSION, analyze,
               compare, digest, load)


def unique(pairs):
    result = {}
    for k, v in pairs:
        if k in result:
            raise ValueError("Duplicate JSON key: " + k)
        result[k] = v
    return result


def read(path):
    return json.loads(Path(path).read_text(), object_pairs_hook=unique)


def report(data, paths):
    cases = {label: dict(cards=names, strategy=label, tower="Tower Princess",
                         release=RELEASE, mode="standard_deck")
             for label, names in read(ROOT / "cases.json").items()}
    cases.update({f"local-{i}": read(p) for i, p in enumerate(paths, 1)})
    rows = {}
    for label, deck in cases.items():
        r = analyze(deck, data)
        rows[label] = dict(deck=r["deck"], strategy=r["strategy"], cost=r["vector"]["total"],
                           air=r["vector"]["providers"].get("air", []),
                           single_points=r["vector"]["concentration"],
                           failures=[f for f in r["scenarios"] if f["residual"] in ("Critical", "High")],
                           unknown=sorted({f["objective"] for f in r["scenarios"] if f["residual"] == "Unknown"}))
    return dict(engine=VERSION, release=RELEASE, hash=digest(), cases=rows, rules=RULES)


def markdown(result):
    yield "# Análise estrutural " + VERSION
    if "cases" in result:
        rows = ["| Caso | Elixir | Campo aéreo | Falhas com residual alto ou crítico |",
                "|---|---|---|---|"]
        for k, r in result["cases"].items():
            rows.append(f"| {k} | {r['cost']} | {', '.join(r['air']) or '?'} | {len(r['failures'])} |")
        yield "\n".join(rows)
    if "changes" in result:
        for i, change in enumerate(result["changes"], 1):
            yield f"## Alternativa {i} em relação à referência"
            yield "Capacidades adicionadas · " + (", ".join(change["added"]) or "nenhuma")
            yield "Capacidades removidas · " + (", ".join(change["removed"]) or "nenhuma")
            for key, values in change["tradeoffs"].get("residual", {}).items():
                yield f"- {key} · {values[0] or 'sem corte'} → {values[1] or 'sem corte'}"
    if "threats" in result:
        for key, t in result["threats"].items():
            yield f"### {key} · {t['description']}"
            yield f"{t['preconditions']} → {t['consequence']}. Verificar {', '.join(t['capabilities'])}."
    if "scenarios" in result:
        yield "## Responsabilidades concentradas"
        for card, goals in result["vector"]["concentration"].items():
            if goals:
                yield f"- {card} · {', '.join(goals)}"
        yield "## Cenários prioritários ou com risco residual alto"
        for f in result["scenarios"]:
            if f["priority"] or f["residual"] in ("High", "Critical"):
                yield (f"- {f['threat']} · {f['objective']} · {', '.join(f['affected']) or 'demanda direta'}"
                       f" → {f['residual']} ({f['preconditions']})")
    for key, value in result.items():
        yield f"## {key}\n\n```json\n{json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True)}\n```"


def main(argv):
    parser = argparse.ArgumentParser(prog="clash_royale_stats structural")
    sub = parser.add_subparsers(dest="action", required=True)
    for action in ("analyze", "compare", "validate", "report", "rules", "threats"):
        p = sub.add_parser(action)
        p.add_argument("--format", choices=["json", "markdown"], default="json")
        if action in ("analyze", "validate", "report"):
            p.add_argument("--deck", action="append" if action == "report" else "store",
                           required=action == "analyze")
        if action == "compare":
            p.add_argument("--deck-a", required=True)
            p.add_argument("--deck-b", action="append", required=True)
    args = parser.parse_args(argv)
    try:
        data = load()
        result = dict(engine=VERSION, release=RELEASE, hash=digest())
        if args.action == "analyze":
            result = analyze(read(args.deck), data)
        elif args.action == "compare":
            result = compare([analyze(read(path), data) for path in [args.deck_a, *args.deck_b]])
        elif args.action == "report":
            result = report(data, args.deck or [])
        elif args.action == "validate":
            if args.deck:
                analyze(read(args.deck), data)
            result.update(valid=True, cases=len(report(data, [])["cases"]))
        elif args.action == "rules":
            result.update(rules=RULES, goals=GOALS, plans=PLANS, slots=data["rules"])
        else:
            result.update(threats=THREATS)
        print("\n\n".join(markdown(result)) if args.format == "markdown"
              else json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
