import json
import unittest

import httpx
from xtikapi import XTikClient, XTikError
from xtikapi_mcp import McpBridge


class TestXTikPython(unittest.TestCase):
    def test_status_and_post_call(self):
        seen = []

        def handler(request: httpx.Request) -> httpx.Response:
            seen.append((request.method, str(request.url), dict(request.headers), request.content.decode()))
            if request.url.path == "/v1/status":
                return httpx.Response(200, json={"ok": True, "endpoints": 229})
            if request.url.path == "/v1/catalog/douyin.videos.search":
                return httpx.Response(
                    200,
                    json={
                        "id": "douyin.videos.search",
                        "platform": "douyin",
                        "resource": "videos",
                        "action": "search",
                        "method": "POST",
                        "path": "/v1/douyin/videos/search",
                        "summary": "Search Douyin",
                        "description": "Search Douyin.",
                        "price": 0.02,
                        "params": [{"name": "keyword", "type": "string", "required": True}],
                    },
                )
            return httpx.Response(
                200,
                json={"data": {"items": [{"id": "v1"}], "has_more": False, "next": None}, "meta": {"request_id": "r1"}},
            )

        http_client = httpx.Client(base_url="https://xtikapi.com", transport=httpx.MockTransport(handler))
        client = XTikClient(api_key="dk_test", client=http_client)
        self.assertEqual(client.status(), {"ok": True, "endpoints": 229})
        res = client.call("douyin.videos.search", {"keyword": "AI"}, max_price_usd=0.05, idempotency_key="idem-12345678")
        self.assertEqual(res["data"]["items"][0]["id"], "v1")
        self.assertEqual(seen[-1][0], "POST")
        self.assertEqual(seen[-1][2]["authorization"], "Bearer dk_test")
        self.assertEqual(seen[-1][2]["x-max-price"], "0.05")

    def test_error_parsing(self):
        def handler(_: httpx.Request) -> httpx.Response:
            return httpx.Response(
                402,
                json={"error": {"code": "insufficient_balance", "message": "Low balance", "charged": False, "retry": False}},
            )

        http_client = httpx.Client(base_url="https://xtikapi.com", transport=httpx.MockTransport(handler))
        client = XTikClient(api_key="dk_test", client=http_client)
        with self.assertRaises(XTikError) as ctx:
            client.call("tiktok.videos.search", {"keyword": "ai"}, method="GET")
        self.assertEqual(ctx.exception.code, "insufficient_balance")
        self.assertFalse(ctx.exception.charged)

    def test_mcp_bridge_missing_key(self):
        bridge = McpBridge(api_key="")
        out = bridge.forward(json.dumps({"jsonrpc": "2.0", "id": 7, "method": "tools/list"}))
        self.assertEqual(len(out), 1)
        parsed = json.loads(out[0])
        self.assertEqual(parsed["error"]["code"], -32001)


if __name__ == "__main__":
    unittest.main()
