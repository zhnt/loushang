"""Explicit user-owned repository endpoints and one bounded HTTPS response."""

from __future__ import annotations

import asyncio
import re
from dataclasses import dataclass, field
from pathlib import Path

import httpx

from loushang.harness.cli._discovery.registry import name
from loushang.harness.cli._discovery.team.catalog import decode, read_file

_LABEL = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
_BASE = re.compile(rf"https://({_LABEL}(?:\.{_LABEL})+)(?::([1-9][0-9]{{0,4}}))?(?:/[A-Za-z0-9_-][A-Za-z0-9._-]*)*")
_DEADLINE = 15


@dataclass(frozen=True, slots=True)
class Endpoint:
    url: str
    token: str | None = field(repr=False)


def endpoints() -> dict[str, Endpoint]:
    path = Path.home() / ".loushang-plugin-repositories.json"
    entries = decode(read_file(path, 32768, private=True))
    if len(entries) > 8:
        raise ValueError("Too many repositories")
    result = {}
    for key, entry in entries.items():
        if not isinstance(entry, dict) or entry.keys() not in ({"url"}, {"url", "token"}):
            raise ValueError("Invalid settings")
        url = entry["url"]
        match = _BASE.fullmatch(url) if isinstance(url, str) and len(url) <= 1024 else None
        if (not match or len(match[1]) > 253 or not match[1].split(".")[-1].isalpha()
                or int(match[2] or 443) > 65535):
            raise ValueError("Invalid URL")
        token = entry.get("token")
        if "token" in entry and (not isinstance(token, str) or not re.fullmatch(r"[-a-zA-Z0-9._~+/]{1,2048}={0,2}", token)):
            raise ValueError("Invalid token")
        result[name(key)] = Endpoint(url, token)
    return result


class Denied(Exception):
    pass


class Unavailable(Exception):
    pass


async def _get(endpoint: Endpoint, filename: str, limit: int) -> bytes:
    headers = {"Accept-Encoding": "identity"}
    if endpoint.token:
        headers["Authorization"] = "Bearer " + endpoint.token
    async with asyncio.timeout(_DEADLINE), httpx.AsyncClient(
        trust_env=False, follow_redirects=False, timeout=5,
    ) as client:
        async with client.stream("GET", f"{endpoint.url}/{filename}", headers=headers) as response:
            if response.status_code in {401, 403}:
                raise Denied
            length = response.headers.get("content-length", "")
            if (response.status_code != 200 or not re.fullmatch("[1-9][0-9]{0,7}", length)
                    or int(length) > limit or "transfer-encoding" in response.headers
                    or response.headers.get("content-encoding", "identity").lower() != "identity"):
                raise Unavailable
            body = bytearray()
            async for chunk in response.aiter_raw():
                if len(body) + len(chunk) > int(length):
                    raise Unavailable
                body.extend(chunk)
            if len(body) != int(length):
                raise Unavailable
            return bytes(body)


def fetch(endpoint: Endpoint, filename: str, limit: int) -> bytes:
    # Worker thread only. Closing a private loop does not join a stalled DNS resolver.
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(_get(endpoint, filename, limit))
    except (httpx.HTTPError, OSError, TimeoutError):
        raise Unavailable from None
    finally:
        loop.close()
