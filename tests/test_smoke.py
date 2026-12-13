"""Smoke tests: python -m unittest discover tests"""
import json, unittest

from blockcat import core, mcp_server


class Smoke(unittest.TestCase):
    def test_search_finds_known_block(self):
        res = core.search("http client", language="python", limit=10)
        self.assertEqual(res["understood"]["language"], "python")
        self.assertIn("pkg:pypi/httpx", [r["id"] for r in res["results"]])

    def test_get_and_yaml(self):
        m = core.get("pkg:pypi/httpx")
        self.assertEqual(m["name"], "httpx")
        self.assertIn("unverified", m)
        self.assertIn("evidence:", core.to_yaml(m))

    def test_mcp_roundtrip(self):
        init = mcp_server.handle({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18"}})
        self.assertEqual(init["result"]["protocolVersion"], "2025-06-18")
        tools = mcp_server.handle({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})["result"]["tools"]
        self.assertEqual({t["name"] for t in tools}, {"search_blocks", "get_block", "find_alternatives", "list_capabilities"})
        out = mcp_server.handle({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                                 "params": {"name": "search_blocks", "arguments": {"query": "parse yaml in rust", "limit": 3}}})
        self.assertFalse(out["result"]["isError"])
        self.assertTrue(json.loads(out["result"]["content"][0]["text"])["results"])
        bad = mcp_server.handle({"jsonrpc": "2.0", "id": 4, "method": "tools/call",
                                 "params": {"name": "get_block", "arguments": {"id": "no-such-block"}}})
        self.assertTrue(bad["result"]["isError"])


if __name__ == "__main__":
    unittest.main()
