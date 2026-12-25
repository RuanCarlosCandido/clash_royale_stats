"""Outcome-free commands only."""

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path

from . import blind as b


def seal(directory, value):
    raw = b.encode(value)
    key = b.digest(raw)
    path = directory / key
    directory.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        with path.open("xb") as stream:
            stream.write(raw)
        path.chmod(0o444)
    if path.read_bytes() != raw:
        raise ValueError("Damaged seal")
    return key


def read(directory, key):
    if len(key) != 64 or not all(c in "0123456789abcdef" for c in key):
        raise ValueError("Invalid seal")
    raw = (directory / key).read_bytes()
    if b.digest(raw) != key:
        raise ValueError("Changed artifact")
    return json.loads(raw)


def run(a):
    data = b.verify()
    if a.action == "hypotheses":
        return b.PROTOCOL.read_text()
    version = {
        "protocol": b.digest(b.PROTOCOL.read_bytes()),
        "engine": b.PIN,
        "release": b.engine.RELEASE,
        "calendar": b.calendar(),
    }
    if a.action == "preregister":
        record = dict(version, at=datetime.now(UTC).isoformat())
        return dict(record, registration=seal(a.directory, record))
    if a.action == "audit":
        report = dict(version, allowed=b.ALLOW)
        if a.snapshot:
            from .stats import check_rows

            snapshot = read(a.directory, a.snapshot)
            check_rows(
                [r for r in snapshot["rows"] if r["split"] != "reserved"],
                snapshot["registration"]["at"],
            )
            report.update(b.audit_snapshot(snapshot, data), snapshot=a.snapshot)
        return report
    if a.action == "blind-evaluate":
        reg = read(a.directory, a.registration)
        if reg != {**version, "at": reg["at"]}:
            raise ValueError("Protocol drift")
        snapshot = b.evaluate(b.project(a.database), data, reg)
        snapshot["implementation"] = b.digest(Path(b.__file__).read_bytes())
        return {
            "snapshot": seal(a.directory, snapshot),
            "events": len(snapshot["rows"]),
        }
    snapshot = read(a.directory, a.snapshot)
    summary = b.coverage(snapshot)
    if a.action == "simulate-power":
        from .stats import simulate

        return simulate(summary["groups"][a.group])
    return dict(
        summary,
        registration=snapshot["registration"],
        snapshot=a.snapshot,
        scope="Exposição potencial. Sem resultados ou observação de execução.",
    )


def main(argv):
    parser = argparse.ArgumentParser(prog="validation")
    parser.add_argument("--directory", type=Path, default=Path("exports/validation"))
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("audit").add_argument("--snapshot")
    for name in ("hypotheses", "preregister"):
        sub.add_parser(name)
    blind = sub.add_parser("blind-evaluate")
    blind.add_argument("--registration", required=True)
    blind.add_argument("--database", type=Path, default=Path("data/population.sqlite"))
    for name in ("readiness", "simulate-power", "report"):
        command = sub.add_parser(name)
        command.add_argument("--snapshot", required=True)
        if name == "simulate-power":
            command.add_argument("--group", required=True)
    try:
        value = run(parser.parse_args(argv))
        print(
            value
            if isinstance(value, str)
            else json.dumps(value, ensure_ascii=False, indent=2)
        )
    except (OSError, ValueError, KeyError) as error:
        parser.error(str(error))
