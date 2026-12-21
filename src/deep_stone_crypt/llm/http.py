"""Minimal JSON-over-HTTP client built on the standard library."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any

from deep_stone_crypt.llm import ProviderError

TIMEOUT_SECONDS = 120


def post_json(url: str, headers: dict[str, str], payload: dict[str, Any]) -> dict[str, Any]:
    request = urllib.request.Request(  # noqa: S310
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"content-type": "application/json", **headers},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:  # noqa: S310
            body = response.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:300]
        raise ProviderError(f"{url} answered HTTP {exc.code}: {detail}") from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise ProviderError(f"cannot reach {url}: {exc}") from exc
    try:
        data = json.loads(body)
    except json.JSONDecodeError as exc:
        raise ProviderError(f"{url} returned invalid JSON") from exc
    if not isinstance(data, dict):
        raise ProviderError(f"{url} returned an unexpected JSON shape")
    return data
