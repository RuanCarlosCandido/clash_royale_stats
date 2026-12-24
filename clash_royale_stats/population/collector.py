"""Serial, rate-aware population acquisition and stratified recruitment."""

import json
import os
import random
import time
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from http.client import HTTPException
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import Request, build_opener

from ..api import NoRedirect, delay
from ..domain import encode
from .db import DB, capture, now, snapshot


class RecruitmentShortfall(RuntimeError):
    """Retain an existing panel when too few replacements are available."""


class Source:
    def __init__(self, db: DB, run: int, spacing: float) -> None:
        self.db, self.run, self.spacing = db, run, max(1.0, spacing)
        self.open = build_opener(NoRedirect()).open
        self.last = 0.0
        self.key = os.getenv("CLASH_ROYALE_API_KEY")
        if not self.key and Path(".env").exists():
            for line in Path(".env").read_text().splitlines():
                k, _, v = line.partition("=")
                if k.strip() == "CLASH_ROYALE_API_KEY":
                    self.key = v.strip().strip("'\"")
        if not self.key:
            raise RuntimeError("Missing CLASH_ROYALE_API_KEY")

    def get(self, path: str, kind: str) -> dict | list | None:
        blocked = self.db.execute("SELECT max(until) FROM cooldown").fetchone()[0]
        if blocked and blocked > time.time():
            raise RuntimeError("Rate limit cooldown still active")
        req = Request(
            "https://api.clashroyale.com/v1" + path, headers={"Authorization": "Bearer " + self.key}
        )
        for attempt in range(3):
            time.sleep(max(0.0, self.spacing - (time.monotonic() - self.last)))
            self.last = time.monotonic()
            wait = 2 ** (attempt + 1)
            body = None
            try:
                with self.open(req, timeout=25) as response:
                    body = json.load(response)
                    code = response.status
            except HTTPError as exc:
                code = exc.code
                wait = max(wait, delay(exc.headers.get("Retry-After"), attempt))
                exc.close()
            except (HTTPException, OSError, ValueError):
                code = 0
            with self.db:
                self.db.execute(
                    "INSERT INTO requests VALUES(?,?,?,?,?)",
                    (self.run, now(), kind, code, time.monotonic() - self.last),
                )
                if code == 429 or wait > 60:
                    self.db.execute(
                        "INSERT INTO cooldown VALUES(?)", (time.time() + max(300, wait),)
                    )
            if code == 200:
                if kind != "log" or not isinstance(body, list):
                    with self.db:
                        snapshot(self.db, self.run, now(), kind, path, body)
                return body
            if code in (401, 403):
                raise RuntimeError(f"HTTP {code}: check API key and public IP allowlist")
            if code == 429 or wait > 60:
                raise RuntimeError(f"HTTP {code}: collection paused, cooldown recorded")
            if code not in (0, 408, 500, 502, 503, 504) or attempt == 2:
                return None
            time.sleep(wait)
        return None


def discover(db: DB, source: Source, cfg: dict) -> None:
    current = list(db.execute("SELECT * FROM membership WHERE until IS NULL"))
    expired = [
        m
        for m in current
        if m["panel"] == "rotating"
        and datetime.fromisoformat(m["since"]) + timedelta(days=cfg["rotation_days"])
        <= datetime.fromisoformat(now())
    ]
    active = Counter(m["panel"] for m in current if m not in expired)
    slots = [p for p in ("fixed", "rotating") for _ in range(cfg[p] - active[p])]
    if not slots:
        return
    rng = random.Random(source.run)
    rng.shuffle(slots)
    reserved = {m["tag"] for m in current}
    reserved.update(
        row[0] for row in db.execute("SELECT tag FROM membership WHERE panel='targeted'")
    )
    groups = defaultdict(list)
    locations = source.get("/locations", "locations")
    locs = {x.get("countryCode"): x["id"] for x in (locations or {}).get("items", [])}
    for region, name in zip(cfg["regions"], cfg["clan_search"], strict=True):
        loc = locs.get(region)
        if not loc:
            continue
        rank = source.get(
            f"/locations/{loc}/pathoflegend/players?limit={max(40, len(slots))}", "ranking"
        )
        for x in (rank or {}).get("items", []):
            groups["ranking"].append(
                (x["tag"], {"region": region, "rank": x.get("rank"), "elo": x.get("eloRating")})
            )
        result = source.get(
            f"/clans?name={quote(name)}&locationId={loc}&minMembers=20&limit=20", "clans"
        )
        clans = sorted((result or {}).get("items", []), key=lambda c: c["clanScore"])
        for clan in clans[:: max(1, len(clans) // max(2, len(slots) // 60))]:
            members = source.get(f"/clans/{quote(clan['tag'])}/members?limit=50", "members")
            for x in (members or {}).get("items", []):
                t = x.get("trophies")
                group = "clan_lower" if t is not None and t < 9000 else "clan_other"
                groups[group].append(
                    (x["tag"], {"region": region, "clan": clan["tag"], "trophies": t})
                )
    # Prefer observations from less represented competitive contexts.
    rows = db.execute("""SELECT p.tag, b.type, b.league, max(b.time) AS seen
                      FROM participants p JOIN battles b ON p.battle=b.id
                      WHERE p.side='opponent' AND b.type IS NOT NULL AND EXISTS(
                          SELECT 1 FROM observations o JOIN captures c ON o.capture=c.id
                          WHERE o.battle=b.id AND c.panel!='targeted')
                      GROUP BY p.tag,b.type,b.league""")
    for r in rows:
        group = (
            "challenge"
            if "challenge" in r["type"].lower()
            else "ranked_context"
            if r["type"] == "pathOfLegend" and r["league"] in range(2, 7)
            else "opponent"
        )
        groups[group].append(
            (r["tag"], {"mode_type": r["type"], "observed_league": r["league"], "seen": r["seen"]})
        )
    for pool in groups.values():
        rng.shuffle(pool)
    cycle = cfg.get(
        "recruitment_cycle",
        [
            "ranking",
            "clan_lower",
            "clan_other",
            "challenge",
            "ranked_context",
            "opponent",
            "clan_lower",
            "clan_other",
            "ranking",
        ],
    )
    selected = []
    while len(selected) < len(slots):
        before = len(selected)
        for method in cycle:
            while groups[method] and len(selected) < len(slots):
                tag, info = groups[method].pop()
                if tag and tag.startswith("#") and tag not in reserved:
                    selected.append((tag, slots[len(selected)], method, encode(info)))
                    reserved.add(tag)
                    break
        if before == len(selected):
            raise RecruitmentShortfall("Insufficient distinct candidates. Existing panel retained.")
    at = now()
    with db:
        db.executemany("UPDATE membership SET until=? WHERE id=?", [(at, m["id"]) for m in expired])
        db.executemany(
            """INSERT INTO membership(tag,panel,method,criteria,since,run)
                       VALUES(?,?,?,?,?,?)""",
            [(*row, at, source.run) for row in selected],
        )


def sync(db: DB, source: Source, cfg: dict) -> None:
    recruitment_failed = False
    try:
        discover(db, source, cfg)
    except RecruitmentShortfall:
        if not db.execute("SELECT 1 FROM membership WHERE until IS NULL").fetchone():
            raise
        recruitment_failed = True
    members = list(
        db.execute("""SELECT m.*,max(c.at) AS latest FROM membership m
        LEFT JOIN captures c ON m.tag=c.owner AND c.panel=m.panel
        WHERE m.until IS NULL GROUP BY m.id ORDER BY latest,m.id""")
    )
    failures = consecutive = 0
    for i, member in enumerate(members, 1):
        tag = member["tag"]
        log = source.get("/players/" + quote(tag) + "/battlelog", "log")
        if isinstance(log, list):
            consecutive = 0
            capture(
                db,
                source.run,
                now(),
                tag,
                member["panel"],
                member["method"],
                log,
                f"{source.run}:{tag}",
            )
        else:
            failures += 1
            consecutive += 1
        if i % 20 == 0:
            print(f"Checked {i}/{len(members)} histories, {failures} failures", flush=True)
        if consecutive >= 5:
            raise RuntimeError("Five consecutive log failures")
    profiles = dict(
        db.execute("SELECT origin,max(at) FROM snapshots WHERE kind='profile' GROUP BY origin")
    )
    paths = ["/players/" + quote(m["tag"]) for m in members]
    for path in sorted(paths, key=lambda p: profiles.get(p, ""))[: cfg["profile_batch"]]:
        if not source.get(path, "profile"):
            failures += 1
    if recruitment_failed:
        raise RecruitmentShortfall("Existing panel polled. Recruitment incomplete.")
    if failures:
        raise RuntimeError(f"Partial collection: {failures} requests unsuccessful")
