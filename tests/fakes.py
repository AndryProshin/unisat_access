"""Test doubles: fake HTTP responses, a fake UNISAT server, a dummy Scene."""

from __future__ import annotations

from urllib.parse import parse_qs, urlparse

import requests


class FakeResponse:
    """Minimal stand-in for requests.Response."""

    def __init__(self, payload=None, content=None, status_code: int = 200):
        self.status_code = status_code
        self._payload = payload
        self.content = content if content is not None else b""

    def json(self):
        if self._payload is None:
            raise ValueError("No JSON payload in this fake response")
        return self._payload

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            raise requests.exceptions.HTTPError(f"{self.status_code} error")

    def iter_content(self, chunk_size: int = 8192):
        for start in range(0, len(self.content), chunk_size):
            yield self.content[start:start + chunk_size]


class FakeServer:
    """
    Stand-in for the UNISAT servers: replaces requests.get.

    Dispatches by the ?request=... query parameter; everything else
    (NGINX files, WMS PNGs) gets `binary` back.
    """

    def __init__(self, fixtures: dict):
        self.fixtures = fixtures      # API request name -> payload
        self.responses = {}           # per-test overrides: name -> payload
        self.binary = b"\x89PNG\r\n\x1a\nfake-binary"
        self.fail_with = None
        self.calls = []

    def get(self, url, **kwargs):
        query = parse_qs(urlparse(url).query)
        self.calls.append({"url": url, "query": query, "kwargs": kwargs})

        if self.fail_with is not None:
            raise self.fail_with

        request = (query.get("request") or [""])[0]
        if request in self.responses:
            payload = self.responses[request]
            if isinstance(payload, FakeResponse):
                return payload
            return FakeResponse(payload=payload)
        if request in self.fixtures:
            return FakeResponse(payload=self.fixtures[request])
        return FakeResponse(content=self.binary)

    # -- helpers -----------------------------------------------------

    def queries(self, request: str):
        """All query dicts for a given ?request= value."""
        return [
            call["query"] for call in self.calls
            if (call["query"].get("request") or [""])[0] == request
        ]

    def last_query(self, request: str):
        found = self.queries(request)
        assert found, f"no {request} request was made"
        return found[-1]

    def count(self, request: str) -> int:
        return len(self.queries(request))

    def urls(self):
        return [call["url"] for call in self.calls]


class DummyScene:
    """Minimal Scene replacement for IndexCalculator (no network)."""

    _params = {"bbox": [0, 0, 1, 1]}
    dt = "2024-08-28 08:45:06"
    satellite = "SENTINEL-2A"
    device = "MSI_BOA"
    station = "ESA"

    # product -> resolution in meters; tests fill this in as needed
    resolutions = {}

    def get_resolution(self, product):
        return self.resolutions.get(product)
