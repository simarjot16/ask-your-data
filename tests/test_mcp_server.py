"""Starts the real MCP server as a separate process and calls it as an AI app would."""

import asyncio
import sys
from pathlib import Path

import pytest

pytest.importorskip("mcp")
from mcp import Client, StdioServerParameters  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def test_server():
    async def session():
        async with Client(StdioServerParameters(command=sys.executable, args=[str(ROOT / "mcp_server.py")])) as client:
            tools = {tool.name: tool for tool in (await client.list_tools()).tools}
            described = await client.call_tool("describe_database", {})
            good = await client.call_tool("run_query", {"sql": "SELECT COUNT(*) AS n FROM orders"})
            bad = await client.call_tool("run_query", {"sql": "SELECT email FROM customers"})
            return tools, described, good, bad

    tools, described, good, bad = asyncio.run(session())
    assert set(tools) == {"describe_database", "run_query"}
    assert all(tool.annotations.read_only_hint for tool in tools.values())
    assert "Net revenue" in described.content[0].text
    assert good.structured_content["columns"] == ["n"] and good.structured_content["rows"][0][0] > 0
    assert bad.is_error and "personal data" in bad.content[0].text
