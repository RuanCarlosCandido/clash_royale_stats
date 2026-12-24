import argparse
import fcntl
import json
import os
import sqlite3
import sys
import tomllib
from datetime import date
from pathlib import Path

from ..domain import utc
from .collector import Source, discover, sync
from .db import DB, PATH, database, import_legacy, now
from .evidence import split_audit, summarize
from .monitor import audit, players, status


def execute(db: DB, args: argparse.Namespace, cfg: dict) -> None:
    task = args.task
    with PATH.with_suffix(".lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise RuntimeError("Population writer already running") from None
        with db:
            db.execute("UPDATE runs SET state='interrupted' WHERE state='running'")
            run = db.execute(
                "INSERT INTO runs(task,started,state) VALUES(?,?,'running')", (task, now())
            ).lastrowid
        state = "failed"
        try:
            if task == "import-3a":
                import_legacy(db, run)
            elif task in ("sync", "discover"):
                source = Source(db, run, cfg["spacing_seconds"])
                (sync if task == "sync" else discover)(db, source, cfg)
            else:
                manage(db, run, args)
            state = "ok"
        finally:
            with db:
                db.execute(
                    "UPDATE runs SET finished=?,state=?,bytes=? WHERE id=?",
                    (now(), state, PATH.stat().st_size, run),
                )
            print(f"Population run {run}: {state}", flush=True)


def manage(db: DB, run: int, args: argparse.Namespace) -> None:
    if args.task == "retire":
        with db:
            if not db.execute(
                "UPDATE membership SET until=? WHERE tag=? AND until IS NULL",
                (now(), args.tag.upper()),
            ).rowcount:
                raise RuntimeError("No active membership for this tag")
        return
    rows = db.execute(
        """SELECT p.tag,count(DISTINCT p.battle) n FROM participants p
                  JOIN event e ON p.battle=e.battle WHERE deck=? AND quality='eligible' AND conflict=0
                  AND NOT EXISTS(SELECT 1 FROM membership m WHERE m.tag=p.tag AND m.until IS NULL)
                  GROUP BY p.tag ORDER BY n DESC,p.tag LIMIT ?""",
        (args.deck, args.limit),
    ).fetchall()
    if not rows:
        raise RuntimeError("No additional pilots found for that composition")
    with db:
        db.executemany(
            """INSERT INTO membership(tag,panel,method,criteria,since,run)
                        VALUES(?,'targeted','composition',?,?,?)""",
            [
                (r["tag"], json.dumps({"deck": args.deck, "appearances": r["n"]}), now(), run)
                for r in rows
            ],
        )


def timestamp(value: str) -> str:
    return utc(value + "T00:00:00Z" if len(value) == 10 else value)


def arguments(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="clash_royale_stats population")
    sub = parser.add_subparsers(dest="task", required=True)
    for task in ("sync", "discover", "import-3a", "players", "audit", "status"):
        sub.add_parser(task)
    target = sub.add_parser("target")
    target.add_argument("--deck", required=True)
    target.add_argument("--limit", type=int, default=1)
    sub.add_parser("retire").add_argument("--tag", required=True)
    for action in ("decks", "coverage", "benchmark", "split-audit"):
        cmd = sub.add_parser(action)
        if action == "split-audit":
            cmd.add_argument("--calibration", type=timestamp, required=True)
            cmd.add_argument("--validation", type=timestamp, required=True)
        for name in ("type", "mode", "patch", "group"):
            cmd.add_argument("--" + name)
        for name in ("start", "end"):
            cmd.add_argument("--" + name, type=timestamp)
        if action == "split-audit":
            cmd.set_defaults(card=None, deck=None, config=None, direct=False, form=None)

        cmd.add_argument("--league", type=int)
        cmd.add_argument("--run", type=int)
        cmd.add_argument(
            "--panel",
            choices=("fixed", "rotating", "legacy", "targeted", "population"),
            default="population",
        )
        if action == "split-audit":
            continue
        for name in ("deck", "config", "card"):
            cmd.add_argument("--" + name)
        cmd.add_argument("--form", choices=("base", "evolution", "hero"))
        cmd.add_argument("--min-games", type=int, default=1)
        cmd.add_argument("--min-pilots", type=int, default=1)
        cmd.add_argument("--by-config", action="store_true")
        cmd.add_argument("--direct", action="store_true")
    a = parser.parse_args(argv)
    if a.task == "split-audit" and a.calibration >= a.validation:
        parser.error("Calibration must start before validation")
    if getattr(a, "start", None) and a.end and a.start >= a.end:
        parser.error("Start must precede end")
    if getattr(a, "form", None) and not a.card:
        parser.error("--form requires --card")
    if any(getattr(a, k, 1) < 1 for k in ("limit", "min_games", "min_pilots")):
        parser.error("Counts must be positive")
    return a


def main(argv: list[str]) -> None:
    os.umask(0o077)
    args = arguments(argv)
    try:
        cfg = tomllib.loads(Path("population.toml").read_text())
        validate(cfg)
        db = database()
        try:
            readers = {
                "status": lambda: status(db, cfg),
                "audit": lambda: audit(db),
                "players": lambda: players(db),
            }
            readers["split-audit"] = lambda: split_audit(db, args, cfg)
            if args.task in ("sync", "discover", "target", "retire", "import-3a"):
                execute(db, args, cfg)
            else:
                db.execute("BEGIN")
                value = readers[args.task]() if args.task in readers else summarize(db, args, cfg)
                print(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False))
        finally:
            db.close()
    except (
        RuntimeError,
        ValueError,
        OSError,
        sqlite3.Error,
        KeyError,
        TypeError,
        AttributeError,
    ) as e:
        sys.exit(str(e) if isinstance(e, RuntimeError) else f"Population error: {type(e).__name__}")


def validate(cfg: dict) -> None:
    for field in ("fixed", "rotating", "profile_batch"):
        if not isinstance(cfg[field], int) or cfg[field] < 0:
            raise RuntimeError("Panel sizes and profile batch must be nonnegative integers")
    for field in ("interval_hours", "rotation_days", "horizon_days", "spacing_seconds"):
        if not 0 < cfg[field] < float("inf"):
            raise RuntimeError("Collection intervals must be positive")
    if not cfg["regions"] or len(cfg["regions"]) != len(cfg["clan_search"]):
        raise RuntimeError("Provide one clan search per region")
    previous = ""
    names = {"unknown"}
    for item in sorted(cfg.get("patch", []), key=lambda p: p["start"]):
        if (
            not (previous <= item["start"] < item["end"] and item["source"])
            or item["name"] in names
        ):
            raise RuntimeError("Invalid or overlapping patch calendar")
        date.fromisoformat(item["start"])
        date.fromisoformat(item["end"])
        previous = item["end"]
        names.add(item["name"])
