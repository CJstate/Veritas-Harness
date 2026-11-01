import json
import sys
from pathlib import Path

from hui.common import ToolCall
from hui.mcp import load_mcp_tools
from hui.policy import Policy
from hui.session import Session
from hui.tools import ToolContext, ToolRegistry, default_registry


def test_mcp_stdio_tools_register_and_calls_use_the_session_log(tmp_path):
    config = tmp_path / "mcp_config.json"
    config.write_text(
        json.dumps(
            {
                "mcpServers": {
                    "echo": {
                        "command": sys.executable,
                        "args": [str(Path(__file__).with_name("mcp_echo_server.py"))],
                    }
                }
            }
        ),
        encoding="utf-8",
    )
    registry = default_registry()
    registry, clients = load_mcp_tools(config, registry)
    assert isinstance(registry, ToolRegistry)
    try:
        assert "mcp__echo__echo" in registry
        call = ToolCall.from_arguments("mcp__echo__echo", {"message": "recorded MCP result"})
        content = registry.execute(call, ToolContext(tmp_path, Policy(tmp_path)))
        assert content == "recorded MCP result"
        session = Session.create(tmp_path / "mcp.jsonl")
        session.record_tool_result(call, content, ok=True, duration_ms=1)
        receipt = Session.load(session.path).tool_results()[0]
        assert receipt["name"] == "mcp__echo__echo"
        assert receipt["arguments"] == {"message": "recorded MCP result"}
        assert receipt["content"] == content
        assert Session.load(session.path).verify() == (True, None)
    finally:
        for client in clients:
            client.close()
