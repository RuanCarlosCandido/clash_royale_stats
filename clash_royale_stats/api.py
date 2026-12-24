import json
import os
import time
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from http.client import HTTPException
from typing import Any
from urllib.error import HTTPError
from urllib.parse import quote, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def delay(value: str | None, attempt: int) -> float:
    if value:
        if value.isdecimal():
            return int(value)
        try:
            return max(0, (parsedate_to_datetime(value) - datetime.now(UTC)).total_seconds())
        except (TypeError, ValueError, OverflowError):
            pass
    return 2**attempt


class Client:
    def __init__(self) -> None:
        self.base = os.getenv("CLASH_ROYALE_API_BASE_URL", "https://api.clashroyale.com/v1").rstrip("/")
        self.key = os.getenv("CLASH_ROYALE_API_KEY", "").strip()
        url = urlsplit(self.base)
        if not self.key or url.scheme != "https" or not url.hostname or url.username or url.query or url.fragment:
            raise ValueError("Configure an API key and an HTTPS API base URL")
        self.open = build_opener(NoRedirect()).open

    def get(self, path: str) -> Any:
        request = Request(self.base + path, headers={"Authorization": "Bearer " + self.key})
        for attempt in range(3):
            wait = 2**attempt
            try:
                with self.open(request, timeout=12) as response:
                    return json.load(response)
            except HTTPError as exc:
                exc.close()
                error = f"HTTP {exc.code} on {path}"
                if exc.code not in (408, 429, 500, 502, 503, 504):
                    break
                wait = delay(exc.headers.get("Retry-After"), attempt)
            except (OSError, HTTPException, ValueError):
                error = f"Transport or invalid response on {path}"
            if attempt < 2 and wait <= 60:
                time.sleep(wait)
            else:
                break
        raise RuntimeError(error)

    def player(self, tag: str) -> dict:
        return self.get("/players/" + quote("#" + tag.lstrip("#"), safe=""))

    def battlelog(self, tag: str) -> list:
        return self.get("/players/" + quote("#" + tag.lstrip("#"), safe="") + "/battlelog")

    def cards(self) -> dict:
        return self.get("/cards")
