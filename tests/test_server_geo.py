"""Isolated unit tests for server/main.py GeoResolver (no network or GCP access)."""

from __future__ import annotations

import importlib.util
import io
import json
import os
import sys
import types
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
SERVER_MAIN_PATH = REPO_ROOT / "server" / "main.py"


def _load_server_main_isolated():
    """Import server/main.py with stubbed FastAPI/GCP clients so tests stay 100% local."""
    stubs: dict[str, types.ModuleType] = {}

    if "fastapi" not in sys.modules:
        fastapi_mod = types.ModuleType("fastapi")

        class _DummyFastAPI:
            def on_event(self, *_args, **_kwargs):
                return lambda fn: fn

            def middleware(self, *_args, **_kwargs):
                return lambda fn: fn

            def post(self, *_args, **_kwargs):
                return lambda fn: fn

            def get(self, *_args, **_kwargs):
                return lambda fn: fn

        fastapi_mod.FastAPI = _DummyFastAPI
        fastapi_mod.HTTPException = Exception
        fastapi_mod.Header = lambda default=None: default
        fastapi_mod.Request = object
        stubs["fastapi"] = fastapi_mod

        fastapi_resp = types.ModuleType("fastapi.responses")
        fastapi_resp.JSONResponse = dict
        stubs["fastapi.responses"] = fastapi_resp

    if "pydantic" not in sys.modules:
        pydantic_mod = types.ModuleType("pydantic")
        pydantic_mod.BaseModel = object
        stubs["pydantic"] = pydantic_mod

    if "google.cloud.storage" not in sys.modules:
        storage_mod = types.ModuleType("google.cloud.storage")
        storage_mod.Client = mock.MagicMock
        stubs["google.cloud.storage"] = storage_mod

    env_overrides = {
        "SKELLYPINGS_SECRET": "test-secret",
        "BACKUP_BUCKET": "test-bucket",
    }

    with mock.patch.dict(sys.modules, stubs), mock.patch.dict(os.environ, env_overrides):
        import google.cloud.firestore as fs_mod

        with mock.patch.object(fs_mod, "Client", return_value=mock.MagicMock()):
            spec = importlib.util.spec_from_file_location("skellypings_server_main", SERVER_MAIN_PATH)
            assert spec is not None and spec.loader is not None
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            return module


class _FakeHTTPResponse:
    def __init__(self, payload: dict[str, object]) -> None:
        self._bytes = json.dumps(payload).encode("utf-8")

    def read(self) -> bytes:
        return self._bytes

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False


class ServerGeoResolverTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.server_main = _load_server_main_isolated()

    def test_skips_private_and_invalid_ips_without_network(self) -> None:
        resolver = self.server_main.GeoResolver(enabled=True)
        with mock.patch("urllib.request.urlopen") as mock_open:
            for ip in ("", "unknown", "127.0.0.1", "10.0.0.5", "192.168.1.10", "::1", "not-an-ip"):
                self.assertIsNone(resolver.lookup(ip))
            mock_open.assert_not_called()

    def test_resolves_public_ip_and_caches_result(self) -> None:
        resolver = self.server_main.GeoResolver(enabled=True, max_size=10, ttl_seconds=3600)
        fake_payload = {
            "status": "success",
            "country": "United States",
            "countryCode": "US",
            "regionName": "Florida",
            "city": "Gainesville",
            "lat": 29.6516,
            "lon": -82.3248,
            "isp": "University of Florida",
        }
        with mock.patch("urllib.request.urlopen", return_value=_FakeHTTPResponse(fake_payload)) as mock_open:
            first = resolver.lookup("8.8.8.8")
            second = resolver.lookup("8.8.8.8")

        self.assertEqual(mock_open.call_count, 1)
        self.assertEqual(first, second)
        assert first is not None
        self.assertEqual(first["country"], "United States")
        self.assertEqual(first["country_code"], "US")
        self.assertEqual(first["city"], "Gainesville")
        self.assertEqual(first["lat"], 29.6516)
        self.assertEqual(first["lon"], -82.3248)
        self.assertNotIn("ip", first)
        self.assertNotIn("query", first)

    def test_timeout_or_error_returns_none_gracefully(self) -> None:
        resolver = self.server_main.GeoResolver(enabled=True)
        with mock.patch("urllib.request.urlopen", side_effect=TimeoutError("timed out")):
            self.assertIsNone(resolver.lookup("1.1.1.1"))

    def test_extract_client_ip_prefers_first_x_forwarded_for(self) -> None:
        req = types.SimpleNamespace(
            headers={"x-forwarded-for": "203.0.113.5, 10.0.0.1"},
            client=types.SimpleNamespace(host="127.0.0.1"),
        )
        self.assertEqual(self.server_main._extract_client_ip(req), "203.0.113.5")


if __name__ == "__main__":
    unittest.main()
