import sqlite3
from pathlib import Path

from .domain import battle_id, digest, encode, signatures, utc, variant

DB = sqlite3.Connection


def connect(path: Path | str) -> DB:
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.executescript("""
    PRAGMA foreign_keys=ON;
    CREATE TABLE IF NOT EXISTS profiles(
      id TEXT PRIMARY KEY, tag TEXT, name TEXT, trophies INTEGER, raw TEXT,
      received TEXT DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE IF NOT EXISTS collection(
      profile TEXT REFERENCES profiles, card INTEGER, tower INTEGER, level INTEGER,
      count INTEGER, evolution_level INTEGER, PRIMARY KEY(profile,card));
    CREATE TABLE IF NOT EXISTS catalog(
      id INTEGER PRIMARY KEY, name TEXT, rarity TEXT, cost INTEGER, max_level INTEGER,
      max_evolution INTEGER, raw TEXT);
    CREATE TABLE IF NOT EXISTS catalogs(
      id TEXT PRIMARY KEY, raw TEXT, received TEXT DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE IF NOT EXISTS battles(
      id TEXT PRIMARY KEY, time TEXT, mode_id INTEGER, mode TEXT, type TEXT, event TEXT,
      arena INTEGER, selection TEXT, league INTEGER, result TEXT, raw TEXT);
    CREATE INDEX IF NOT EXISTS chronology ON battles(time);
    CREATE TABLE IF NOT EXISTS participants(
      battle TEXT REFERENCES battles, side TEXT, seat INTEGER, tag TEXT, name TEXT,
      crowns INTEGER, king_hp INTEGER, princess_hp TEXT, leaked REAL,
      trophies INTEGER, trophy_change INTEGER, deck TEXT, config TEXT,
      PRIMARY KEY(battle,side,seat));
    CREATE TABLE IF NOT EXISTS played(
      battle TEXT, side TEXT, seat INTEGER, tower INTEGER, slot INTEGER, card INTEGER,
      name TEXT, level INTEGER, cost INTEGER, rarity TEXT, evolution_level INTEGER,
      max_evolution INTEGER, variant TEXT, PRIMARY KEY(battle,side,seat,tower,slot),
      FOREIGN KEY(battle,side,seat) REFERENCES participants);
    CREATE TABLE IF NOT EXISTS notes(
      battle TEXT REFERENCES battles, category TEXT, note TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE IF NOT EXISTS experiments(
      id TEXT PRIMARY KEY, name TEXT, hypothesis TEXT, deck TEXT, config TEXT,
      start TEXT, end TEXT, observations TEXT, previous TEXT REFERENCES experiments, changes TEXT);
    """)
    return db


def save_card(db: DB, card: dict, *, official: bool = False) -> None:
    action = "REPLACE" if official else "IGNORE"
    db.execute(f"INSERT OR {action} INTO catalog VALUES(?,?,?,?,?,?,?)",
               (card["id"], card["name"], card.get("rarity"), card.get("elixirCost"),
                card.get("maxLevel"), card.get("maxEvolutionLevel"), encode(card)))


def save_player(db: DB, key: str, side: str, seat: int, player: dict) -> None:
    hp = player.get("princessTowersHitPoints")
    db.execute("INSERT INTO participants VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
               (key, side, seat, player["tag"], player.get("name"), player.get("crowns"),
                player.get("kingTowerHitPoints"), None if hp is None else encode(hp),
                player.get("elixirLeaked"), player.get("startingTrophies"),
                player.get("trophyChange"), *signatures(player)))
    for tower, field in enumerate(("cards", "supportCards")):
        for slot, c in enumerate(player.get(field) or []):
            save_card(db, c)
            db.execute("INSERT INTO played VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                       (key, side, seat, tower, slot, c["id"], c["name"], c.get("level"),
                        c.get("elixirCost"), c.get("rarity"), c.get("evolutionLevel"),
                        c.get("maxEvolutionLevel"), variant(c)))


def ingest(db: DB, profile: dict, battles: list, catalog: dict | None = None) -> int:
    if not isinstance(battles, list):
        raise ValueError("Expected a battle array")
    added = 0
    with db:
        owner = db.execute("SELECT tag FROM profiles LIMIT 1").fetchone()
        if owner and owner[0] != profile["tag"]:
            raise ValueError("Use a separate database per player")
        if catalog is not None:
            db.execute("INSERT OR IGNORE INTO catalogs(id,raw) VALUES(?,?)",
                       (digest(catalog), encode(catalog)))
            for c in catalog["items"] + (catalog.get("supportItems") or []):
                save_card(db, c, official=True)
        snapshot = digest(profile)
        db.execute("INSERT OR IGNORE INTO profiles(id,tag,name,trophies,raw) VALUES(?,?,?,?,?)",
                   (snapshot, profile["tag"], profile.get("name"), profile.get("trophies"), encode(profile)))
        for tower, field in enumerate(("cards", "supportCards")):
            for c in profile.get(field) or []:
                save_card(db, c)
                db.execute("INSERT OR IGNORE INTO collection VALUES(?,?,?,?,?,?)",
                           (snapshot, c["id"], tower, c.get("level"), c.get("count"), c.get("evolutionLevel")))
        for b in battles:
            if not any(p["tag"] == profile["tag"] for p in b["team"]):
                raise ValueError("Profile and team do not match")
            key = battle_id(b)
            a, z = (b[s][0].get("crowns") for s in ("team", "opponent"))
            result = None if None in (a, z) else "win" if a > z else "loss" if a < z else "draw"
            mode = b["gameMode"]
            inserted = db.execute("INSERT OR IGNORE INTO battles VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                                  (key, utc(b["battleTime"]), mode["id"], mode["name"], b.get("type"),
                                   b.get("eventTag"), (b.get("arena") or {}).get("id"),
                                   b.get("deckSelection"), b.get("leagueNumber"), result, encode(b)))
            if inserted.rowcount:
                added += 1
                for side in ("team", "opponent"):
                    for seat, player in enumerate(b[side]):
                        save_player(db, key, side, seat, player)
    return added
