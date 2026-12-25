"""Statistical layer for synthetic trials. No database access."""

from collections import Counter
from datetime import datetime

import numpy as np
from scipy.optimize import minimize
from scipy.special import expit
from scipy.stats import norm, rankdata

from .blind import partition

BLOCKS = (
    "capacity",
    "dependency",
    "redundancy",
    "vulnerability",
    "threat",
    "synergy",
    "residual",
)


def outcome(value):
    return {"win": 1, "loss": 0}.get(value)


def classify(interval, margin, sign=1):
    if interval is None:
        return "Not testable with available data"
    lo, hi = sorted(sign * x for x in interval)
    if lo >= margin:
        return "Supported"
    if hi <= -margin:
        return "Contradicted"
    if -margin < lo and hi < margin:
        return "Practically negligible"
    return "Inconclusive"


def check_rows(rows, cutoff):
    seen = set()
    events = set()
    for row in rows:
        people = sorted(p["player"] for p in row["pair"])
        event = (row["time"], *people)
        if len(set(people)) != 2 or event in events or row["id"] in seen:
            raise ValueError("Duplicate event")
        seen.add(row["id"])
        events.add(event)
        split = row["split"]
        if partition(row["time"], cutoff) != split or split == "reserved":
            raise ValueError("Temporal leakage")
        if (
            split != "development"
            and partition(row["first_run"], cutoff) == "development"
        ):
            raise ValueError("Prior capture")


def history(rows):
    """Only development labels. Equal timestamps cannot inform one another."""
    records = Counter()
    wins = Counter()
    usage = Counter()
    result = {}

    def available(row):
        return max(
            datetime.fromisoformat(row["time"]),
            datetime.fromisoformat(row["available"]),
        )

    prior = iter(
        sorted(
            (
                row
                for row in rows
                if row["split"] == "development" and row.get("available")
            ),
            key=available,
        )
    )
    event = next(prior, None)
    for r in sorted(rows, key=lambda row: datetime.fromisoformat(row["time"])):
        while event and available(event) < datetime.fromisoformat(r["time"]):
            for i, p in enumerate(event["pair"]):
                tag = p["player"]
                records[tag] += 1
                wins[tag] += int(event["y"] != i)
                usage[tag, p["code"]] += 1
            event = next(prior, None)
        sides = []
        for p in r["pair"]:
            tag = p["player"]
            rate = (1 + wins[tag]) / (2 + records[tag])
            sides.append(
                dict(
                    rate=rate,
                    experience=np.log1p(usage[tag, p["code"]]),
                    cold=int(not records[tag]),
                    level=np.mean(list(p["levels"].values())),
                    **{f"league/{r['league']}": rate},
                )
            )
        result[r["id"]] = sides
    return result


def features(profile, context, cells, omit=None):
    v = profile["vector"]
    deck = profile["deck"]
    basic = Counter("card/" + n for n in deck["cards"])
    basic["tower/" + deck["tower"]] = 1
    basic.update("form/" + k + "/" + f for k, f in deck["forms"].items())
    basic.update("type/" + t for t in profile["types"].values())
    basic["cost"] = v["total"] or 0
    basic["unknown_cost"] = sum(c is None for c in v["costs"].values())
    taxonomy = Counter(
        "role/" + role for roles in profile["roles"].values() for role in roles
    )
    taxonomy.update(
        "risk/" + r for risks in profile["base_risks"].values() for r in risks
    )
    blocks = {
        "capacity": {k: len(names) for k, names in v["providers"].items()},
        "dependency": {
            "singles": len(profile["single_points"]),
            "unique": sum(map(len, v["concentration"].values())),
            "gated": sum(bool(x) for x in v["activation"].values()),
            "support": len(v["support"]),
        },
        "redundancy": v["redundancy"],
        "vulnerability": {
            k: int(f) for k, f in profile["flags"].items() if k != "bait"
        },
        "threat": Counter(h + "/" + cell for h, cell in cells.items()),
        "synergy": Counter(
            [s[0] for s in v["synergy"]]
            + (["bait"] if profile["flags"]["bait"] else [])
        ),
        "residual": Counter(
            k + "/" + name + "/" + state
            for k in ("severity", "residual")
            for name, state in v[k].items()
        ),
    }
    structural = {
        k + "/" + name: x
        for k, values in blocks.items()
        if k != omit
        for name, x in values.items()
    }
    return context, basic, taxonomy, structural


def metrics(y, p):
    y, p = np.asarray(y), np.clip(p, 1e-12, 1 - 1e-12)
    n = y.sum()
    auc = (
        (rankdata(p)[y == 1].sum() - n * (n + 1) / 2) / (n * (len(y) - n))
        if 0 < n < len(y)
        else None
    )
    bins = (10 * p).astype(int)
    return {
        "logloss": -np.mean(y * np.log(p) + (1 - y) * np.log1p(-p)),
        "brier": np.mean((y - p) ** 2),
        "auc": auc,
        "calibration": [
            (int(i), int(sum(bins == i)), p[bins == i].mean(), y[bins == i].mean())
            for i in np.unique(bins)
        ],
    }


def fit(x, y, penalty):
    def loss(w):
        t = x @ w
        return (
            np.logaddexp(0, t).sum() - y @ t + penalty * (w @ w) / 2,
            x.T @ (expit(t) - y) + penalty * w,
        )

    res = minimize(loss, np.zeros(x.shape[1]), jac=True, method="L-BFGS-B")
    if not res.success:
        raise ValueError(res.message)
    return res.x


def benchmark(rows, decks, cutoff, omit=None):
    """Requires already oriented, quality-reviewed labels and compatible patch."""
    check_rows(rows, cutoff)
    if omit and omit not in BLOCKS:
        raise ValueError("Unknown block")
    rows = [
        r
        for r in rows
        if r["y"] in (0, 1)
        and r.get("available")
        and (
            r["split"] == "validation"
            or partition(r["available"], cutoff) == r["split"]
        )
    ]
    patches = {r["patch"] for r in rows}
    if len(patches) != 1 or "/" in next(iter(patches)):
        raise ValueError("Need one confirmed patch")
    masks = [
        np.array([r["split"] == s for r in rows])
        for s in ("development", "calibration", "validation")
    ]
    if not all(m.any() for m in masks):
        raise ValueError("Missing split")
    train, cal, test = masks
    past = history(rows)
    y = np.array([r["y"] for r in rows])
    values = [Counter() for r in rows]
    inputs = [
        [
            features(decks[p["code"]], past[r["id"]][i], r[k], omit)
            for i, (p, k) in enumerate(zip(r["pair"], ("AB", "BA")))
        ]
        for r in rows
    ]
    pred = {"A": np.full(test.sum(), 0.5)}
    penalties = {}
    for index, name in enumerate("BCDE"):
        for value, (a, b) in zip(values, inputs):
            value.update(a[index])
            value.subtract(b[index])
        columns = sorted({key for v, t in zip(values, train) if t for key in v})
        x = np.array([[v[k] for k in columns] for v in values], dtype=float)
        choices = []
        for penalty in (1, 10, 100):
            w = fit(x[train], y[train], penalty)
            choices.append((metrics(y[cal], expit(x[cal] @ w))["logloss"], penalty, w))
        _, penalties[name], weights = min(choices, key=lambda item: item[0])
        pred[name] = expit(x[test] @ weights)
    return penalties, pred, {k: metrics(y[test], p) for k, p in pred.items()}


def interaction(cells, y, controls=(), weights=None):
    if set(cells) != {"00", "01", "10", "11"}:
        return None
    a, b = np.array([list(s) for s in cells], float).T
    x = np.column_stack([np.ones(len(y)), a, b, a * b, *controls])
    w = np.ones(len(y)) if weights is None else np.sqrt(weights)
    coef, _, rank, _ = np.linalg.lstsq(x * w[:, None], w * y, rcond=None)
    return coef[3] if rank == x.shape[1] else None


def clusters(rows, decks):
    return [
        {("day", r["time"][:10])}
        | {("pilot", p["player"]) for p in r["pair"]}
        | {("family", tuple(decks[p["code"]]["family"])) for p in r["pair"]}
        for r in rows
    ]


def interval(keys, statistic, alpha=0.05, reps=9999):
    rng = np.random.default_rng(61)
    names = sorted(set.union(*keys))
    index = {name: i for i, name in enumerate(names)}
    groups = [[index[k] for k in sorted(row)] for row in keys]
    values = []
    for _ in range(reps):
        factors = rng.exponential(size=len(names))
        weights = np.array([factors[g].prod() for g in groups])
        value = statistic(weights)
        if value is None or not np.isfinite(value):
            return None
        values.append(value)
    return np.quantile(values, [alpha / 2, 1 - alpha / 2])


def paired_loss(y, d, e):
    def loss(p):
        return -np.log(
            np.clip(np.where(np.asarray(y) == 1, p, 1 - np.asarray(p)), 1e-12, 1)
        )

    return loss(d) - loss(e)


def simulate(group, reps=5000):
    """Gaussian planning approximation with cluster variance, not final inference."""
    rng = np.random.default_rng(61)
    results = {}
    for h, cells in group["contrasts"].items():
        if any(c["n"] == 0 for c in cells.values()):
            results[h] = "missing cell"
            continue
        critical = norm.ppf(1 - 0.025 / (3 if h in ("H1", "H2", "H3") else 1))
        scenarios = {}
        for label, rho, concentration, freq in (
            ("observed", 0.05, 1, 1),
            ("concentrated", 0.15, 2, 1),
            ("rare", 0.05, 1, 0.5),
        ):
            variance = 0
            for cell, c in cells.items():
                n = c["n"] * (freq if cell[1] == "1" else 1)
                effective = min(
                    n, max(1, c["effective"] * (n / c["n"]) / concentration)
                )
                variance += 0.25 * ((1 - rho) / n + rho / effective)
            noise = rng.normal(size=reps)
            scenarios[label] = {}
            for pp in (0, 3, 5, 10, 15):
                shift = pp / 100 / np.sqrt(variance)
                scenarios[label][pp] = {
                    "detection": float(np.mean(abs(noise + shift) > critical)),
                    "supported": float(
                        np.mean(noise + shift > critical + 0.05 / np.sqrt(variance))
                    ),
                    "independent_cohorts_80": int(
                        np.ceil(((critical + norm.ppf(0.8)) / shift) ** 2)
                    )
                    if pp
                    else None,
                }
        results[h] = scenarios
    if "pilots" in group:
        # Paired differences in log loss. Scenario SDs, never fitted on outcomes.
        pilots = group["pilots"]
        n = group["events"]
        results["H8"] = {}
        for sd in (0.05, 0.10, 0.20):
            se = sd * np.sqrt(0.95 / n + 0.05 / min(n, pilots["effective"]))
            z = 0.005 / se
            results["H8"][str(sd)] = {
                "detection": float(
                    np.mean(abs(rng.normal(size=reps) + z) > norm.ppf(0.975))
                ),
                "independent_cohorts_80": int(
                    np.ceil(((norm.ppf(0.975) + norm.ppf(0.8)) / z) ** 2)
                ),
            }
    return results


def novelty(rows, decks):
    """Separate subsets, never require the intersection of all three."""
    known = [set(), set(), set()]
    subsets = {"players": [], "compositions": [], "families": []}
    for r in sorted(rows, key=lambda r: r["time"]):
        groups = [
            (
                p["player"],
                tuple(sorted(decks[p["code"]]["deck"]["cards"])),
                tuple(decks[p["code"]]["family"]),
            )
            for p in r["pair"]
        ]
        for previous, current, ids in zip(known, zip(*groups), subsets.values()):
            if r["split"] in ("development", "calibration"):
                previous.update(current)
            elif r["split"] == "validation" and previous.isdisjoint(current):
                ids.append(r["id"])
    return subsets
