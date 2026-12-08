import io
import json
import unittest
import urllib.error
from email.message import Message
from unittest.mock import patch

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from apiverket import ApiverketClient, ApiverketError, SANDBOX_API_KEY


class _FakeHTTPResponse:
    def __init__(self, payload: dict) -> None:
        self._bytes = json.dumps(payload).encode("utf-8")

    def read(self) -> bytes:
        return self._bytes

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


class ApiverketClientTests(unittest.TestCase):
    def test_defaults_to_sandbox_key_and_normalizes_org_number(self) -> None:
        captured = {}

        def fake_urlopen(req, timeout=None):
            captured["url"] = req.full_url
            captured["auth"] = req.get_header("Authorization")
            captured["timeout"] = timeout
            return _FakeHTTPResponse(
                {
                    "meta": {
                        "mode": "test",
                        "sources": [{"agency": "Bolagsverket", "freshness": "live"}],
                    },
                    "data": {"org_number": "5560125790", "name": "Demo AB"},
                }
            )

        with patch.dict("os.environ", {}, clear=True):
            client = ApiverketClient(timeout=9.5)

        self.assertEqual(client.api_key, SANDBOX_API_KEY)
        with patch("urllib.request.urlopen", side_effect=fake_urlopen):
            res = client.company("556012-5790")

        self.assertEqual(captured["url"], "https://apiverket.se/v1/companies/5560125790")
        self.assertEqual(captured["auth"], "Bearer sk_test_demo")
        self.assertEqual(captured["timeout"], 9.5)
        self.assertEqual(res.mode, "test")
        self.assertEqual(res.data["name"], "Demo AB")
        self.assertEqual(res.sources[0]["agency"], "Bolagsverket")

    def test_encodes_query_params_and_skips_none(self) -> None:
        captured = {}

        def fake_urlopen(req, timeout=None):
            captured["url"] = req.full_url
            return _FakeHTTPResponse({"meta": {}, "data": {"hours": []}})

        client = ApiverketClient(api_key="sk_test_demo")
        with patch("urllib.request.urlopen", side_effect=fake_urlopen):
            client.electricity_prices("se3", date=None)
            self.assertEqual(captured["url"], "https://apiverket.se/v1/energy/electricity/SE3")
            client.electricity_prices("se4", date="2026-12-08")
            self.assertEqual(
                captured["url"],
                "https://apiverket.se/v1/energy/electricity/SE4?date=2026-12-08",
            )

    def test_parses_structured_apiverket_error(self) -> None:
        err_payload = json.dumps(
            {
                "error": {
                    "code": "rate_limit_exceeded",
                    "message": "Daily quota reached.",
                    "guidance": {"action": "upgrade_plan"},
                }
            }
        ).encode("utf-8")
        hdrs = Message()
        http_err = urllib.error.HTTPError(
            url="https://apiverket.se/v1/weather/stockholm",
            code=429,
            msg="Too Many Requests",
            hdrs=hdrs,
            fp=io.BytesIO(err_payload),
        )

        client = ApiverketClient(api_key="sk_test_demo")
        with patch("urllib.request.urlopen", side_effect=http_err):
            with self.assertRaises(ApiverketError) as ctx:
                client.weather("stockholm")

        self.assertEqual(ctx.exception.status_code, 429)
        self.assertEqual(ctx.exception.code, "rate_limit_exceeded")
        self.assertEqual(ctx.exception.guidance, {"action": "upgrade_plan"})


if __name__ == "__main__":
    unittest.main()
