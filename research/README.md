# External data feasibility run

Run from the checkout root with Python 3.12. The scripts use only the standard
library and existing domain functions. They never open the personal database.
The sole SQLite experiment uses :memory:. The local .env must contain a simple
CLASH_ROYALE_API_KEY assignment. No credentials are required for offline analysis.
The destination is pinned to the official HTTPS host. No redirects or proxy
services are requested by these scripts.

## Reproduce the analysis offline

With the captured data/phase3a/*.json.gz files in place, run

```bash
python3 -m research.audit
python3 -m research.tables > /tmp/phase3a-tables.md
diff -u reports/phase3a-tables.md /tmp/phase3a-tables.md
.venv/bin/python -m pytest tests/test_research.py
```

audit.json contains full aggregate distributions including all deck counts,
pilots, wins, raw card levels and forms by mode. Generated tables contain no
player tags. The analysis assumes a trusted, complete snapshot from one run.
No raw files are distributed. New captures will differ.

## One bounded capture

Use a fresh checkout or privately archive the whole data/phase3a directory
before starting a new snapshot. Never mix captures. Keep raw files private.
From the project root run each command once, in order.

```bash
python3 -m research.collect
python3 -m research.sample
python3 -m research.recheck
python3 -m research.audit
python3 -m research.tables > /tmp/phase3a-tables.md
```

collect probes discovery routes. sample picks the lowest clan score from each
of two search result pages, uses limited member lists, then queries a maximum
of 40 distinct initial accounts and at most two opponents per stratum with a
hard total of 50. One profile per primary stratum checks skill metadata.
recheck is a single extra pass over nine fixed positions of the original sample.
Only use it if these positions exist. Rerunning with cached responses makes
no additional requests for those paths. A mismatch stops the run. There is
one second of sleep before each request, no retries and no scheduling.
On throttling or transient errors stop and respect Retry-After before resuming.
Review status codes, group sizes and data shapes after a fresh capture.
A missing or empty discovery result may require revising the sampling design.

The two-digit filenames map to request order, not stable public IDs. The
local gzip envelopes include API responses and identifying request paths.
Retain only for the authorized study and remove private data when no longer
needed. Never commit them. See [findings](../reports/phase3a.md).
