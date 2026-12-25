"""Explicit post-seal boundary. No SQL adapter or command for unblinding."""

from . import read
from .blind import PIN, PROTOCOL, digest
from .stats import check_rows, outcome


def link(directory, snapshot_id, registration_id, labels):
    snapshot = read(directory, snapshot_id)
    registration = read(directory, registration_id)
    if (
        snapshot["registration"] != registration
        or registration["engine"] != PIN
        or registration["protocol"] != digest(PROTOCOL.read_bytes())
    ):
        raise ValueError("Registration mismatch")
    rows = [r for r in snapshot["rows"] if r["split"] != "reserved"]
    check_rows(rows, registration["at"])
    linked = []
    for row in rows:
        label = labels.get(row["id"])
        if not label or label["conflict"] or outcome(label["result"]) is None:
            continue
        players = [p["player"] for p in row["pair"]]
        seat = players.index(label["perspective"])
        linked.append(dict(row, y=outcome(label["result"]) ^ seat))
    return linked
