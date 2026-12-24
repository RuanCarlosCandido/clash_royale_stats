"""Operational accounting by UTC capture date, independent of battle dates."""

from collections import Counter, defaultdict
from datetime import datetime

from .db import DB, PATH, now
from .evidence import TIERS, competitive_group, context_period


def seconds(start: str, end: str) -> float:
    return (datetime.fromisoformat(end) - datetime.fromisoformat(start)).total_seconds()


def players(db: DB) -> list[dict]:
    return [
        dict(r)
        for r in db.execute("""
        SELECT m.id,m.tag,m.panel,m.method,m.criteria,m.since,m.until,c.at AS last_seen,
               c.size AS history_length,c.overlap,
               CASE WHEN c.id IS NULL THEN 'unobserved' WHEN c.size=0 THEN 'empty'
                    WHEN c.previous IS NULL THEN 'baseline'
                    WHEN c.size>c.overlap THEN 'changed' ELSE 'unchanged' END AS activity
        FROM membership m LEFT JOIN captures c ON c.id=(
          SELECT id FROM captures WHERE owner=m.tag AND panel=m.panel AND at>=m.since
            AND (m.until IS NULL OR at<m.until) ORDER BY at DESC LIMIT 1)
        ORDER BY m.id""")
    ]


def audit(db: DB) -> dict:
    def counts(sql: str) -> dict:
        return dict(db.execute(sql))

    return {
        "integrity": db.execute("PRAGMA integrity_check").fetchone()[0],
        "foreign_key_errors": len(db.execute("PRAGMA foreign_key_check").fetchall()),
        "quality": counts("SELECT quality,count(*) FROM event GROUP BY quality"),
        "conflicts": db.execute("SELECT count(*) FROM event WHERE conflict=1").fetchone()[0],
        "issues": counts("SELECT issue,count(*) FROM observations WHERE issue!='' GROUP BY issue"),
        "observers": counts("""SELECT n,count(*) FROM (
                    SELECT battle,count(DISTINCT owner) n FROM observations JOIN captures ON capture=id
                    WHERE battle IS NOT NULL GROUP BY battle) GROUP BY n"""),
        "missing_events": db.execute("""SELECT count(*) FROM battles WHERE NOT EXISTS
                    (SELECT 1 FROM observations o WHERE o.battle=battles.id)""").fetchone()[0],
        "mismatched_captures": db.execute("""SELECT count(*) FROM captures WHERE size !=
                    (SELECT count(*) FROM observations WHERE capture=captures.id)""").fetchone()[0],
        "repeated_payloads": db.execute("""SELECT count(*)-count(DISTINCT hash)
                    FROM observations""").fetchone()[0],
        "by_mode": [
            dict(r)
            for r in db.execute("""SELECT type,mode,quality,count(*) games
                    FROM battles JOIN event ON id=battle GROUP BY type,mode,quality ORDER BY games DESC""")
        ],
    }


def growth(db: DB, cfg: dict, by_run: dict) -> None:
    # Only non-targeted panel matches contribute to milestones.
    query = """WITH first AS (
      SELECT o.battle,min(c.run) AS start_run FROM observations o JOIN captures c ON c.id=o.capture
      WHERE c.panel IN ('fixed','rotating') AND o.battle IS NOT NULL GROUP BY o.battle)
      SELECT f.start_run,f.battle,b.time,b.mode_id,b.type,b.mode,b.league,p.deck,p.tag,
             CASE WHEN count(p.trophies) OVER pair=2 THEN min(p.trophies) OVER pair END AS low
      FROM first f JOIN event e ON e.battle=f.battle JOIN battles b ON b.id=f.battle
      JOIN participants p ON p.battle=f.battle
      WHERE e.quality='eligible' AND e.conflict=0 WINDOW pair AS (PARTITION BY f.battle) ORDER BY start_run,f.battle"""
    pilots, decks = set(), set()
    contexts = {}
    previous = None
    for row in db.execute(query):
        stats = by_run[row["start_run"]]
        deck, tag = row["deck"], row["tag"]
        if deck not in decks:
            stats["new_compositions"] += 1
            decks.add(deck)
        if tag not in pilots:
            stats["new_pilots"] += 1
            pilots.add(tag)
        ctx = (
            deck,
            row["mode_id"],
            row["type"],
            row["league"],
            competitive_group(row["type"], row["mode"], row["league"], row["low"]),
            context_period(row["time"][:10], cfg),
        )
        if ctx not in contexts:
            contexts[ctx] = [0, set(), None]
        n, people, last = contexts[ctx]
        before = len(people)
        people.add(tag)
        after = n + int(last != row["battle"])
        contexts[ctx] = [after, people, row["battle"]]
        if row["battle"] != previous:
            stats["new_panel_eligible"] += 1
            previous = row["battle"]
        for g, p in TIERS:
            if after >= g and len(people) >= p and (n < g or before < p):
                stats[f"reached_{g}_{p}"] += 1


def status(db: DB, cfg: dict) -> dict:
    runs = [dict(r) for r in db.execute("SELECT * FROM runs ORDER BY id")]
    by_run = {
        r["id"]: Counter(
            dict(
                requests=0,
                http_errors=0,
                rate_limits=0,
                transport_errors=0,
                observations=0,
                new_events=0,
                duplicates=0,
                invalid=0,
                empty=0,
                nonempty=0,
                changed=0,
                unchanged=0,
                possible_losses=0,
                new_pilots=0,
                new_compositions=0,
                new_panel_eligible=0,
                **{f"reached_{g}_{p}": 0 for g, p in TIERS},
            )
        )
        for r in runs
    }
    for run, code, n in db.execute("SELECT run,status,count(*) FROM requests GROUP BY run,status"):
        counter = by_run[run]
        counter["requests"] += n
        counter["http_errors"] += n * (code >= 400)
        counter["transport_errors"] += n * (code == 0)
        counter["rate_limits"] += n * (code == 429)
    for (
        r
    ) in db.execute("""SELECT c.run,c.size,c.overlap,p.size AS prior,p.panel AS last_panel,c.panel
                           FROM captures c LEFT JOIN captures p ON p.id=c.previous"""):
        counter = by_run[r["run"]]
        counter["observations"] += r["size"]
        counter["nonempty" if r["size"] else "empty"] += 1
        if r["prior"] is not None:
            counter["changed" if r["size"] > r["overlap"] else "unchanged"] += 1
            counter["possible_losses"] += int(bool(r["prior"] and r["size"] and not r["overlap"]))
    for run, n in db.execute("SELECT first_run,count(*) FROM event GROUP BY first_run"):
        by_run[run]["new_events"] = n
    for run, n in db.execute("""SELECT run,count(*) FROM captures JOIN observations ON capture=id
                              WHERE battle IS NULL GROUP BY run"""):
        by_run[run]["invalid"] = n
    growth(db, cfg, by_run)
    daily, total = defaultdict(Counter), Counter()
    last_end = first_sync = previous_start = None
    gaps = []
    size = 0
    current = now()
    for r in runs:
        c = by_run[r["id"]]
        c["duplicates"] = c["observations"] - c["new_events"] - c["invalid"]
        c["seconds"] = round(seconds(r["started"], r["finished"]), 2) if r["finished"] else 0
        if r["bytes"] is not None:
            c["growth_bytes"] = r["bytes"] - size
            size = r["bytes"]
        if r["task"] == "sync":
            first_sync = first_sync or r["started"]
            if r["state"] == "ok":
                if (
                    previous_start
                    and seconds(previous_start, r["started"]) > cfg["interval_hours"] * 3600 + 600
                ):
                    gaps.append(
                        {
                            "start": previous_start,
                            "end": r["started"],
                            "hours": seconds(previous_start, r["started"]) / 3600,
                        }
                    )
                last_end = r["finished"]
                previous_start = r["started"]
        daily[r["started"][:10]].update(c)
        total.update(c)
        r.update(c)
    if previous_start and seconds(previous_start, current) > cfg["interval_hours"] * 3600 + 600:
        gaps.append(
            {"start": previous_start, "end": None, "hours": seconds(previous_start, current) / 3600}
        )
    # Count distinct owners, not polls. A quiet window is not proof of inactivity.
    seen_day, recent_day = defaultdict(set), defaultdict(set)
    for day, tag, recent in db.execute("""
        SELECT substr(r.started,1,10),c.owner,max(CASE WHEN
          julianday(c.at)-julianday(b.time) BETWEEN 0 AND 1 THEN 1 ELSE 0 END)
        FROM captures c JOIN runs r ON r.id=c.run
        LEFT JOIN observations o ON o.capture=c.id LEFT JOIN battles b ON b.id=o.battle
        WHERE c.panel!='legacy' GROUP BY 1,2"""):
        seen_day[day].add(tag)
        if recent:
            recent_day[day].add(tag)
    for day, counts in daily.items():
        counts["active_24h"] = len(recent_day[day])
        counts["no_recent_24h"] = len(seen_day[day] - recent_day[day])
    total["ever_active_24h"] = len(set().union(*recent_day.values()))
    total["never_recent_24h"] = len(
        set().union(*seen_day.values()) - set().union(*recent_day.values())
    )
    for c in [*daily.values(), total, *runs]:
        n = c["new_panel_eligible"]
        c["reached_10_3_per_1000"] = 1000 * c["reached_10_3"] / n if n else None
    active = [r for r in players(db) if not r["until"]]
    return {
        "as_of": current,
        "bytes": PATH.stat().st_size,
        "panels": Counter(r["panel"] for r in active),
        "methods": Counter(r["method"] for r in active),
        "latest_activity": Counter(r["activity"] for r in active),
        "first_sync": first_sync,
        "last_success": last_end,
        "gaps": gaps,
        "horizon_days": cfg["horizon_days"],
        "total": total,
        "daily": daily,
        "runs": runs,
    }
