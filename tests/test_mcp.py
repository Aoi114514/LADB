from __future__ import annotations

import asyncio
import importlib.util

import pytest

pytestmark = pytest.mark.skipif(
    importlib.util.find_spec("fastmcp") is None,
    reason="FastMCP dependency is not installed in the test environment",
)


def test_mcp_lists_and_calls_core_tools(service):
    from fastmcp import Client

    from ladb.server.mcp_server import create_mcp_server

    async def exercise() -> None:
        server = create_mcp_server(service=service)
        async with Client(server) as client:
            names = {tool.name for tool in await client.list_tools()}
            assert {
                "memory_write",
                "memory_search",
                "knowledge_query",
                "event_record",
                "schema_extend",
                "reflection_record",
            } <= names
            write = await client.call_tool(
                "memory_write",
                {
                    "content": "MCP tools expose local knowledge",
                    "importance": 0.8,
                },
            )
            assert write.data["saved"] is True
            search = await client.call_tool(
                "memory_search", {"query": "MCP local knowledge"}
            )
            assert search.data[0]["content"] == "MCP tools expose local knowledge"

    asyncio.run(exercise())
