import io
import json
import threading
import unittest
from unittest.mock import patch
import urllib.error
import urllib.parse
import urllib.request

from app import create_server


class FakeResponse:
    def __init__(self, body, status=200):
        self.status = status
        self._data = json.dumps(body).encode("utf-8")

    def read(self):
        return self._data

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


class StockApiTest(unittest.TestCase):
    def setUp(self):
        self.server = create_server(host="127.0.0.1", port=0)
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.addCleanup(self._stop_server)

    def _stop_server(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)

    def _request(self, path, method="GET"):
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}{path}", method=method)
        try:
            with urllib.request.urlopen(req, timeout=5) as res:
                return res.status, json.loads(res.read().decode("utf-8")), dict(res.headers)
        except urllib.error.HTTPError as err:
            with err:
                return err.code, json.loads(err.read().decode("utf-8")), dict(err.headers)

    def test_api_routes_with_stand_in_finnhub_data(self):
        real_urlopen = urllib.request.urlopen
        calls = 0

        def fake_urlopen(req, timeout=8):
            nonlocal calls
            url = req.full_url if isinstance(req, urllib.request.Request) else req
            if not url.startswith("https://finnhub.io"):
                return real_urlopen(req, timeout=timeout)
            calls += 1
            parsed = urllib.parse.urlsplit(url)
            symbol = urllib.parse.parse_qs(parsed.query)["symbol"][0]
            if symbol == "DOWN":
                raise urllib.error.HTTPError(
                    url, 500, "Internal Server Error", {}, io.BytesIO(b"")
                )
            if parsed.path.endswith("/company-news"):
                return FakeResponse([{"headline": "Hello", "datetime": 1700000000}])
            if symbol == "NOPE":
                return FakeResponse({"c": 0, "t": 0})
            return FakeResponse({"c": 100, "d": 1, "dp": 1, "t": 1700000000})

        with patch("urllib.request.urlopen", side_effect=fake_urlopen):
            status, body, headers = self._request("/stocks/aapl")
            self.assertEqual(status, 200)
            self.assertEqual(body["price"], 100)
            self.assertEqual(body["symbol"], "AAPL")
            self.assertEqual(body["asOf"], "2023-11-14T22:13:20.000Z")
            self.assertEqual(headers.get("Access-Control-Allow-Origin"), "*")

            status, _, _ = self._request("/stocks/AAPL")
            self.assertEqual(status, 200)
            self.assertEqual(calls, 1, "second request is served from cache")

            status, news, _ = self._request("/news/AAPL")
            self.assertEqual(status, 200)
            self.assertEqual(news[0]["headline"], "Hello")
            self.assertEqual(news[0]["publishedAt"], "2023-11-14T22:13:20.000Z")

            status, _, _ = self._request("/stocks/NOPE")
            self.assertEqual(status, 404)

            status, _, _ = self._request("/stocks/DOWN")
            self.assertEqual(status, 502)

            status, health, _ = self._request("/health")
            self.assertEqual(status, 200)
            self.assertEqual(health, {"ok": True})

            status, _, _ = self._request("/stocks/AAPL", method="POST")
            self.assertEqual(status, 405)

            status, _, _ = self._request("/unknown")
            self.assertEqual(status, 404)
