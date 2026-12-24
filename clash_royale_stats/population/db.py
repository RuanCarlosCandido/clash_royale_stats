"""Independent population store. A capture is an observation, not a new match."""

import gzip
import json
import sqlite3
import zlib
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import unquote

from ..domain import battle_id, digest, encode, signatures, utc
from ..store import DB, connect, save_player

PATH = Path("data/population.sqlite")
SIDES = ("team", "opponent")


def now() -> str:
    return datetime.now(UTC).isoformat(timespec="microseconds")


def database() -> DB:
    PATH.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    if PATH.exists():
        db = sqlite3.connect(f"file:{PATH}?mode=rw", uri=True, timeout=30)
        if db.execute("PRAGMA application_id").fetchone()[0] != 33402:
            db.close()
            raise RuntimeError("Refusing non-population database")
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        return db
    db = connect(PATH)
    db.executescript("""
    PRAGMA application_id=33402;
    CREATE TABLE IF NOT EXISTS runs(
      id INTEGER PRIMARY KEY, task TEXT, started TEXT, finished TEXT, state TEXT,
      bytes INTEGER, note TEXT);
    CREATE TABLE IF NOT EXISTS requests(
      run INTEGER REFERENCES runs, at TEXT, route TEXT, status INTEGER, elapsed REAL);
    CREATE TABLE IF NOT EXISTS membership(
      id INTEGER PRIMARY KEY, tag TEXT, panel TEXT, method TEXT, criteria TEXT,
      since TEXT, until TEXT, run INTEGER REFERENCES runs);
    CREATE UNIQUE INDEX IF NOT EXISTS active ON membership(tag) WHERE until IS NULL;
    CREATE TABLE IF NOT EXISTS snapshots(
      run INTEGER REFERENCES runs, at TEXT, kind TEXT, origin TEXT, payload BLOB,
      UNIQUE(run,kind,origin));
    CREATE TABLE IF NOT EXISTS captures(
      id INTEGER PRIMARY KEY, run INTEGER REFERENCES runs, at TEXT, owner TEXT,
      panel TEXT, method TEXT, size INTEGER, previous INTEGER, overlap INTEGER,
      source TEXT UNIQUE);
    CREATE INDEX IF NOT EXISTS by_owner ON captures(owner,at);
    CREATE TABLE IF NOT EXISTS event(
      battle TEXT PRIMARY KEY REFERENCES battles, first_run INTEGER REFERENCES runs,
      fingerprint TEXT, quality TEXT, conflict INTEGER DEFAULT 0);
    CREATE TABLE IF NOT EXISTS payloads(
      hash TEXT PRIMARY KEY, raw BLOB);
    CREATE TABLE IF NOT EXISTS observations(
      capture INTEGER REFERENCES captures, position INTEGER, battle TEXT REFERENCES battles,
      hash TEXT REFERENCES payloads, issue TEXT, PRIMARY KEY(capture,position));
    CREATE INDEX IF NOT EXISTS by_battle ON observations(battle);
    CREATE INDEX IF NOT EXISTS by_hash ON observations(hash);
    CREATE INDEX IF NOT EXISTS by_deck ON participants(deck);
    CREATE INDEX IF NOT EXISTS by_tag ON participants(tag);
    CREATE TABLE IF NOT EXISTS cooldown(until REAL);
    """)
    return db


def snapshot(db: DB, run: int, at: str, kind: str, origin: str, value: object) -> None:
    db.execute(
        "INSERT OR IGNORE INTO snapshots VALUES(?,?,?,?,?)",
        (run, at, kind, origin, zlib.compress(encode(value).encode())),
    )


def normalize(db: DB, run: int, owner: str, b: dict, raw: bytes) -> tuple[str, str]:
    key = battle_id(b)
    teams = [b[s] for s in SIDES]
    if not all(teams) or owner not in [p["tag"] for p in b["team"]]:
        raise ValueError("Missing side or wrong owner")
    mode = b["gameMode"]
    people = [p for team in teams for p in team]
    fingerprint = digest(
        [
            b.get("type"),
            b.get("deckSelection"),
            sorted(
                (
                    p["tag"],
                    p.get("crowns"),
                    signatures(p),
                    sorted(
                        (c["id"], c.get("level"))
                        for field in ("cards", "supportCards")
                        for c in p.get(field) or []
                    ),
                )
                for p in people
            ),
        ]
    )
    old = db.execute("SELECT fingerprint FROM event WHERE battle=?", (key,)).fetchone()
    if old:
        if old[0] != fingerprint:
            db.execute("UPDATE event SET conflict=1 WHERE battle=?", (key,))
            return key, "conflict"
        return key, ""
    a, z = [t[0].get("crowns") for t in teams]
    result = None if None in (a, z) else "win" if a > z else "loss" if z > a else "draw"
    quality = "eligible"
    if not b.get("type") or not mode.get("name") or not b.get("deckSelection") or result is None:
        quality = "incomplete"
    elif (
        len(people) != 2
        or b["deckSelection"] != "collection"
        or b["type"] in ("boatBattle", "riverRaceDuel")
    ):
        quality = "incompatible"
    elif any(
        len(p.get("cards") or []) != 8
        or not p.get("supportCards")
        or any(c.get("level") is None for c in p["cards"])
        for p in people
    ):
        quality = "incomplete"
    db.execute(
        "INSERT INTO battles VALUES(?,?,?,?,?,?,?,?,?,?,?)",
        (
            key,
            utc(b["battleTime"]),
            mode["id"],
            mode.get("name"),
            b.get("type"),
            b.get("eventTag"),
            (b.get("arena") or {}).get("id"),
            b.get("deckSelection"),
            b.get("leagueNumber"),
            result,
            raw,
        ),
    )
    for side in SIDES:
        for seat, player in enumerate(b[side]):
            save_player(db, key, side, seat, player)
    db.execute("INSERT INTO event VALUES(?,?,?,?,0)", (key, run, fingerprint, quality))
    return key, ""


def capture(
    db: DB, run: int, at: str, tag: str, panel: str, method: str, log: list, source: str
) -> None:
    if db.execute("SELECT 1 FROM captures WHERE source=?", (source,)).fetchone():
        return
    prev = db.execute(
        "SELECT id FROM captures WHERE owner=? AND at<? ORDER BY at DESC LIMIT 1", (tag, at)
    ).fetchone()
    with db:
        cid = db.execute(
            """INSERT INTO captures(run,at,owner,panel,method,size,previous,source)
                          VALUES(?,?,?,?,?,?,?,?)""",
            (run, at, tag, panel, method, len(log), prev[0] if prev else None, source),
        ).lastrowid
        for i, b in enumerate(log):
            blob = encode(b).encode()
            h = digest(b)
            known = db.execute(
                "SELECT battle,issue FROM observations JOIN captures ON capture=id "
                "WHERE hash=? AND owner=? AND battle IS NOT NULL LIMIT 1",
                (h, tag),
            ).fetchone()
            if known:
                key, issue = known
            else:
                raw = zlib.compress(blob)
                db.execute("INSERT OR IGNORE INTO payloads VALUES(?,?)", (h, raw))
                db.execute("SAVEPOINT one")
                try:
                    key, issue = normalize(db, run, tag, b, raw)
                except (
                    KeyError,
                    TypeError,
                    ValueError,
                    IndexError,
                    AttributeError,
                    OverflowError,
                    sqlite3.ProgrammingError,
                ) as exc:
                    db.execute("ROLLBACK TO one")
                    key, issue = None, "invalid:" + type(exc).__name__
                db.execute("RELEASE one")
            db.execute("INSERT INTO observations VALUES(?,?,?,?,?)", (cid, i, key, h, issue))
        if prev:
            db.execute(
                """UPDATE captures SET overlap=(SELECT count(*) FROM
                        (SELECT battle FROM observations WHERE capture=? AND battle IS NOT NULL
                         INTERSECT SELECT battle FROM observations WHERE capture=?)) WHERE id=?""",
                (cid, prev[0], cid),
            )


def import_legacy(db: DB, run: int) -> None:
    files = sorted(Path("data/phase3a").glob("*.json.gz"))
    if not files:
        raise ValueError("No Phase 3A files")
    for f in files:
        label = f.name.split(".")[0]
        r = json.loads(gzip.decompress(f.read_bytes()))
        path = unquote(r["path"])
        if path.endswith("/battlelog"):
            capture(db, run, r["at"], path.split("/")[2], "legacy", label, r["body"], f.name)
        else:
            with db:
                if not db.execute(
                    "SELECT 1 FROM snapshots WHERE kind='legacy' AND origin=?", (path,)
                ).fetchone():
                    snapshot(db, run, r["at"], "legacy", path, r["body"])
