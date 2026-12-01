from __future__ import annotations

import unittest

import httpx

from saman_mcp import http as public_http


class HttpCacheTests(unittest.TestCase):
    def setUp(self) -> None:
        self.old_client = public_http._client
        self.old_cache = dict(public_http._cache)
        public_http._cache.clear()
        self.requests = []

    def tearDown(self) -> None:
        if public_http._client is not None:
            public_http._client.close()
        public_http._client = self.old_client
        public_http._cache.clear()
        public_http._cache.update(self.old_cache)

    def client(self, handler):
        public_http._client = httpx.Client(transport=httpx.MockTransport(handler), verify=True,
                                           follow_redirects=False)

    def test_cache_separates_accept_headers(self) -> None:
        def handler(request):
            self.requests.append(request.headers["accept"])
            return httpx.Response(200, headers={"content-type": "text/plain"}, content=request.headers["accept"].encode())
        self.client(handler)
        a = public_http.fetch("https://www.sb24.com/cache-test", accept="text/plain")
        b = public_http.fetch("https://www.sb24.com/cache-test", accept="application/xml")
        self.assertEqual(len(self.requests), 2)
        self.assertNotEqual(a.sha256, b.sha256)

    def test_cache_hit_rechecks_size_and_refresh_bypasses_cache(self) -> None:
        calls = 0
        def handler(_request):
            nonlocal calls
            calls += 1
            return httpx.Response(200, headers={"content-type": "text/html"}, content=(b"x" * calls))
        self.client(handler)
        first = public_http.fetch("https://www.sb24.com/cache-test", max_bytes=10)
        with self.assertRaises(public_http.SourceError) as error:
            public_http.fetch("https://www.sb24.com/cache-test", max_bytes=0)
        self.assertEqual(error.exception.code, "response_too_large")
        refreshed = public_http.fetch("https://www.sb24.com/cache-test", max_bytes=10, force_refresh=True)
        self.assertEqual(calls, 2)
        self.assertNotEqual(first.sha256, refreshed.sha256)
        self.assertEqual(refreshed.freshness, "live")

    def test_errors_are_not_cached_and_expired_entries_are_not_returned(self) -> None:
        calls = 0
        def handler(_request):
            nonlocal calls
            calls += 1
            if calls <= 2:
                return httpx.Response(503)
            return httpx.Response(200, headers={"content-type": "text/html"}, content=b"ok")
        self.client(handler)
        url = "https://www.sb24.com/cache-test"
        with self.assertRaises(public_http.SourceError):
            public_http.fetch(url)
        live = public_http.fetch(url)
        self.assertEqual(live.body, b"ok")
        key = public_http._cache_key(url, "text/html,application/pdf,application/vnd.ms-excel,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        deadline, cached = public_http._cache[key]
        public_http._cache[key] = (0, cached)
        again = public_http.fetch(url)
        self.assertEqual(calls, 4)
        self.assertEqual(again.freshness, "live")

    def test_cache_capacity_is_bounded(self) -> None:
        old_capacity = public_http._CACHE_CAPACITY
        public_http._CACHE_CAPACITY = 2
        try:
            self.client(lambda _request: httpx.Response(200, headers={"content-type": "text/html"}, content=b"ok"))
            for path in ("one", "two", "three"):
                public_http.fetch("https://www.sb24.com/" + path)
            self.assertLessEqual(len(public_http._cache), 2)
        finally:
            public_http._CACHE_CAPACITY = old_capacity


if __name__ == "__main__":
    unittest.main(verbosity=2)
