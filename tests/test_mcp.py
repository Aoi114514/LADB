from __future__ import annotations

import asyncio
import importlib.util
import json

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

            resources = {str(item.uri) for item in await client.list_resources()}
            assert "ladb://skills" in resources
            templates = {
                str(item.uriTemplate)
                for item in await client.list_resource_templates()
            }
            assert "ladb://skills/{skill_name}/{file_path*}" in templates
            index_result = await client.read_resource("ladb://skills")
            index = json.loads(index_result[0].text)
            assert {item["name"] for item in index["skills"]} == {
                "engineering-project-standards",
                "godot-csharp-project-standards",
                "ladb",
            }
            skill_result = await client.read_resource(
                "ladb://skills/engineering-project-standards/SKILL.md"
            )
            assert "name: engineering-project-standards" in skill_result[0].text
            godot_skill_result = await client.read_resource(
                "ladb://skills/godot-csharp-project-standards/SKILL.md"
            )
            assert (
                "name: godot-csharp-project-standards"
                in godot_skill_result[0].text
            )

    asyncio.run(exercise())


def test_mcp_skill_resources_do_not_initialize_storage(tmp_path):
    from fastmcp import Client

    from ladb.config import Settings
    from ladb.server.mcp_server import create_mcp_server

    database_path = tmp_path / "unused.sqlite3"

    async def exercise() -> None:
        server = create_mcp_server(
            settings=Settings(database_path=database_path)
        )
        async with Client(server) as client:
            result = await client.read_resource("ladb://skills")
            assert json.loads(result[0].text)["skills"]

    asyncio.run(exercise())
    assert not database_path.exists()
