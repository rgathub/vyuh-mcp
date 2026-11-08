"""Live end-to-end test: real MCP server over stdio against localmailer.

Opt-in: set VYUH_MCP_LIVE_TEST=1 plus VYUH_MAILER_BASE_URL (default
http://127.0.0.1:8080) and VYUH_MAILER_API_TOKEN (mint with
`docker compose exec app python -m app.tokens mint <mailbox>`).
"""
import asyncio
import json
import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


@unittest.skipUnless(os.environ.get("VYUH_MCP_LIVE_TEST") == "1",
                     "set VYUH_MCP_LIVE_TEST=1 for the live MCP test")
class LiveMcpTest(unittest.TestCase):
    def test_stdio_list_inbox(self):
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client

        async def run():
            params = StdioServerParameters(
                command=sys.executable, args=["-m", "vyuh_mcp"],
                cwd=str(ROOT), env=dict(os.environ))
            async with stdio_client(params) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    tools = await session.list_tools()
                    names = [t.name for t in tools.tools]
                    self.assertIn("list_inbox", names)
                    self.assertIn("read_inbox_message", names)
                    self.assertIn("send_email", names)
                    result = await session.call_tool(
                        "list_inbox", {"page": 1, "query": ""})
                    payload = json.loads(result.content[0].text)
                    self.assertTrue(payload["ok"])
                    self.assertIn("messages", payload)
                    uids = [m["uid"] for m in payload["messages"]]
                    self.assertIn("1", uids)
                    read = await session.call_tool(
                        "read_inbox_message", {"uid": "1"})
                    msg = json.loads(read.content[0].text)
                    self.assertTrue(msg["ok"])
                    self.assertEqual(msg["subject"], "mcp live probe")
                    self.assertIn("live mailbox probe", msg["body_text"])

        asyncio.run(run())


if __name__ == "__main__":
    unittest.main()
