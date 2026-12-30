from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import re
import sys
import threading
import time
from urllib.parse import urlsplit

import provider

ROUTE_RE = re.compile(r"/(stocks|news)/([A-Za-z0-9.-]{1,12})")
CACHE_MAX_SIZE = 500


def create_server(host="", port=0):
    cache = {}
    cache_lock = threading.Lock()

    def cached(key, ttl, load):
        now = time.monotonic()
        with cache_lock:
            hit = cache.get(key)
            if hit is not None and now < hit[1]:
                return hit[0]
        data = load()
        if data is not None:
            with cache_lock:
                if key not in cache and len(cache) >= CACHE_MAX_SIZE:
                    cache.pop(next(iter(cache)))
                cache[key] = (data, time.monotonic() + ttl)
        return data

    class Handler(BaseHTTPRequestHandler):
        def _send(self, status, body):
            payload = json.dumps(body).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def send_error(self, code, message=None, explain=None):
            if code == 501:
                self._send(405, {"error": "Only GET is supported"})
                return
            super().send_error(code, message, explain)

        def log_message(self, format, *args):
            return

        def do_GET(self):
            pathname = urlsplit(self.path).path
            if pathname == "/health":
                self._send(200, {"ok": True})
                return

            match = ROUTE_RE.fullmatch(pathname)
            if not match:
                self._send(404, {"error": "Not found"})
                return

            kind, raw = match.groups()
            symbol = raw.upper()

            try:
                if kind == "stocks":
                    data = cached(f"q:{symbol}", 15, lambda: provider.get_quote(symbol))
                else:
                    data = cached(f"n:{symbol}", 300, lambda: provider.get_news(symbol))
                if data is None:
                    self._send(404, {"error": "Symbol not found"})
                    return
                self._send(200, data)
            except Exception as err:
                print(err, file=sys.stderr)
                self._send(502, {"error": "Data provider unavailable"})

    return ThreadingHTTPServer((host, port), Handler)
