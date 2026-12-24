"""Small, local-only feasibility run against Supercell's official API."""
import gzip
import json
import os
from datetime import UTC, datetime
from pathlib import Path
from time import perf_counter, process_time, sleep
from urllib.error import HTTPError, URLError
from urllib.request import Request, build_opener

from clash_royale_stats.api import NoRedirect

ROOT = Path("data/phase3a")
BASE = "https://api.clashroyale.com/v1"


def token() -> str:
    for line in Path(".env").read_text().splitlines():
        k, _, v = line.partition("=")
        if k.strip() == "CLASH_ROYALE_API_KEY":
            return v.strip().strip("'\"")
    raise SystemExit("Missing local key")


def read(label: str) -> dict:
    return json.loads(gzip.decompress((ROOT / f"{label}.json.gz").read_bytes()))


def fetch(label: str, path: str) -> dict | list:
    ROOT.mkdir(mode=0o700, parents=True, exist_ok=True)
    dest = ROOT / f"{label}.json.gz"
    if dest.exists():
        cached = read(label)
        if cached["path"] != path:
            raise SystemExit(f"Cache mismatch for {label}")
        return cached["body"]
    sleep(1)
    start, cpu = perf_counter(), process_time()
    req = Request(BASE + path, headers={"Authorization": "Bearer " + token()})
    try:
        with build_opener(NoRedirect()).open(req, timeout=45) as response:
            status, headers = response.status, response.headers
            raw = response.read()
            body = json.loads(raw)
    except HTTPError as exc:
        status, headers, raw, body = exc.code, exc.headers, b"", None
        exc.close()
        if status in (401, 403, 429) or status >= 500:
            raise SystemExit(f"{label}: HTTP {status}, stopped. Retry-After: {headers.get('Retry-After')}") from None
    except (URLError, OSError, ValueError):
        raise SystemExit(f"{label}: request failed, stopped") from None
    elapsed = perf_counter() - start
    record = dict(path=path, status=status, at=datetime.now(UTC).isoformat(),
                  bytes=len(raw), elapsed=elapsed, body=body,
                  headers={k:v for k,v in headers.items() if 'ratelimit' in k.lower().replace('-','')
                           or k.lower() in ('cache-control','retry-after','date')})
    temp = dest.with_suffix(".partial")
    with gzip.open(temp, "wt") as f:
        json.dump(record, f, ensure_ascii=False)
    temp.replace(dest)
    print(label, status, len(body.get("items", [])) if isinstance(body, dict) else len(body or []),
          round(elapsed, 3), round(process_time()-cpu, 4), flush=True)
    return body


if __name__ == "__main__":
    os.umask(0o077)
    fetch("locations", "/locations")
    fetch("seasons", "/locations/global/seasons")
    fetch("boards", "/leaderboards")
    fetch("global", "/locations/global/rankings/players?limit=8")
    fetch("pol", "/locations/global/pathoflegend/players?limit=8")
    br = next(x["id"] for x in read("locations")["body"]["items"] if x.get("countryCode") == "BR")
    region = f"/locations/{br}"
    season = read("seasons")["body"]["items"][-1]["id"]
    fetch("regional", region + "/pathoflegend/players?limit=8")
    fetch("previous", f"/locations/global/pathoflegend/{season}/rankings/players?limit=2")
    fetch("clans", f"/clans?name=Brasil&locationId={br}&minMembers=15&limit=10")
    fetch("br_trophies", region + "/rankings/players?limit=2")
    fetch("br_clans", region + "/rankings/clans?limit=2")
    fetch("alternate", f"/clans?name=banana&locationId={br}&minMembers=15&limit=10")
