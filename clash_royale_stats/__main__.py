import argparse
import fcntl
import json
import os
from pathlib import Path
import sqlite3
import sys

from .analysis import load, report
from .api import Client
from .domain import utc
from .render import TITLES, markdown, write_csv
from .store import DB, connect, ingest

SECTIONS = {"summary": ["summary", "mode"], "decks": ["deck", "config"],
            "matchups": ["card", "pair"], "battles": ["battles"], "export": list(TITLES)}


def positive(value: str) -> int:
    if int(value) < 1:
        raise argparse.ArgumentTypeError("Expected a positive integer")
    return int(value)


def timestamp(value: str) -> str:
    return utc(value + "T00:00:00Z" if len(value) == 10 else value)


def parser() -> argparse.ArgumentParser:
    cli = argparse.ArgumentParser()
    cli.add_argument("--db", type=Path, default=Path("stats.sqlite"))
    commands = cli.add_subparsers(dest="command", required=True)
    validation = commands.add_parser("validation", add_help=False)
    validation.add_argument("-h", "--help", action="store_true")
    validation.add_argument("argv", nargs=argparse.REMAINDER)
    generation = commands.add_parser("generation", add_help=False, help="Offline deck generation")
    generation.add_argument("-h", "--help", action="store_true")
    generation.add_argument("argv", nargs=argparse.REMAINDER)
    structural = commands.add_parser("structural", add_help=False, help="Offline structural analysis")
    structural.add_argument("-h", "--help", action="store_true")
    structural.add_argument("argv", nargs=argparse.REMAINDER)
    knowledge = commands.add_parser("knowledge", add_help=False, help="Offline card knowledge")
    knowledge.add_argument("-h", "--help", action="store_true")
    knowledge.add_argument("--release")
    knowledge.add_argument("argv", nargs=argparse.REMAINDER)
    population = commands.add_parser("population", add_help=False, help="Independent population pilot")
    population.add_argument("-h", "--help", action="store_true")
    population.add_argument("argv", nargs=argparse.REMAINDER)
    simulation = commands.add_parser("simulation", add_help=False, help="Offline statistical lab")
    simulation.add_argument("-h", "--help", action="store_true")
    simulation.add_argument("argv", nargs=argparse.REMAINDER)
    commands.add_parser("sync")
    imp = commands.add_parser("import-json")
    for key in ("profile", "battles"):
        imp.add_argument("--" + key, type=Path, required=True)
    note = commands.add_parser("note")
    for key in ("battle", "category", "text"):
        note.add_argument(key)
    experiments = commands.add_parser("experiment").add_subparsers(dest="action", required=True)
    experiments.add_parser("list")
    add = experiments.add_parser("add")
    add.add_argument("id")
    for key in ("name", "hypothesis", "previous", "changes", "observations"):
        add.add_argument("--" + key, required=key in ("name", "hypothesis"))
    for name, command in [("add", add)] + [(k, commands.add_parser(k)) for k in SECTIONS]:
        for field in ("start", "end"):
            command.add_argument("--" + field, type=timestamp, required=name == "add")
        group = command.add_mutually_exclusive_group(required=True) if name == "add" else command
        group.add_argument("--config")
        group.add_argument("--deck")
        if name != "add":
            command.add_argument("--mode")
            command.add_argument("--min-samples", type=positive, default=3)
        if name == "battles":
            command.add_argument("--limit", type=positive, default=30)
        if name == "export":
            command.add_argument("--format", choices=("json", "csv", "markdown"), default="markdown")
    return cli


def collect(db: DB, args: argparse.Namespace) -> None:
    with Path(str(args.db) + ".lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise RuntimeError("Collection already running") from None
        if args.command == "sync":
            tag = os.getenv("CLASH_ROYALE_PLAYER_TAG", "").strip().lstrip("#").upper()
            if not tag:
                raise ValueError("Set CLASH_ROYALE_PLAYER_TAG")
            client = Client()
            added = ingest(db, client.player(tag), client.battlelog(tag), client.cards())
        else:
            added = ingest(db, json.loads(args.profile.expanduser().read_text()),
                           json.loads(args.battles.expanduser().read_text()))
        total = db.execute("SELECT count(*) FROM battles").fetchone()[0]
        print(f"Added {added} battles, {total} stored.")


def run(db: DB, a: argparse.Namespace) -> None:
    if a.command in ("sync", "import-json"):
        return collect(db, a)
    if a.command == "note":
        with db:
            db.execute("INSERT INTO notes(battle,category,note) VALUES(?,?,?)",
                       (a.battle, a.category, a.text))
        return
    if a.command == "experiment" and a.action == "list":
        print(json.dumps([dict(e) for e in db.execute("SELECT * FROM experiments")], indent=2))
        return
    if a.start and a.end and a.start >= a.end:
        raise ValueError("Start must precede end")
    if a.command == "experiment":
        with db:
            db.execute("""INSERT INTO experiments VALUES(:id,:name,:hypothesis,:deck,:config,
                          :start,:end,:observations,:previous,:changes)""", vars(a))
        return
    games = load(db, a.start or "", a.end or "Z", a.mode, a.deck, a.config)
    if a.command == "battles":
        games = games[:a.limit]
    fmt = getattr(a, "format", "markdown")
    if fmt == "csv":
        return write_csv(games)
    data = report(db, games, a.min_samples)
    data["filters"] = {k: vars(a)[k] for k in ("start", "end", "mode", "deck", "config")}
    if fmt == "json":
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        markdown(data, SECTIONS[a.command])


def main() -> None:
    args = parser().parse_args()
    if args.command == "validation":
        from .validation import main as validate
        return validate(args.argv or ["--help"])
    if args.command == "generation":
        from .generation import main as generate
        return generate(args.argv or ["--help"])
    if args.command == "structural":
        try:
            from .structural.cli import main as structural_main
        except ImportError as exc:
            sys.exit(f"{exc}. Install requirements-knowledge.txt")
        return structural_main(args.argv or ["--help"])
    if args.command == "knowledge":
        try:
            from .knowledge import main as knowledge_main
        except ImportError:
            sys.exit("Install requirements-knowledge.txt to use the knowledge CLI")
        version = ["--release", args.release] if args.release else []
        return knowledge_main(version + (args.argv or ["--help"]))
    if args.command == "population":
        from .population.cli import main as population_main
        return population_main(args.argv or ["--help"])
    if args.command == "simulation":
        try:
            from .simulation.cli import main as simulate
            return simulate(args.argv or ["--help"])
        except ImportError as exc:
            sys.exit(f"{exc}. Install requirements-lab.txt")
        except (ValueError, OSError) as exc:
            sys.exit(f"Simulation error: {exc}")
    try:
        db = connect(args.db)
        try:
            run(db, args)
        finally:
            db.close()
    except (OSError, sqlite3.Error, RuntimeError, ValueError, LookupError, TypeError, AttributeError) as exc:
        message = str(exc) if isinstance(exc, (RuntimeError, sqlite3.Error, OSError)) else "Invalid input or configuration"
        key = os.getenv("CLASH_ROYALE_API_KEY")
        sys.exit("Error: " + (message.replace(key, "[redacted]") if key else message))


if __name__ == "__main__":
    main()
