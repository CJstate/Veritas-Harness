"""Minimal, standard-library MCP client for newline-delimited stdio servers."""

from __future__ import annotations

import json
import os
import queue
import re
import subprocess
import threading
from pathlib import Path
from typing import Any

from hui import __version__
from hui.common import ToolError
from hui.tools import Tool, ToolRegistry


class MCPClient:
    """One configured MCP server; calls are logged by the normal agent tool loop."""

    def __init__(self, name: str, config: dict[str, Any]):
        command = config.get("command")
        if not isinstance(command, str) or not command:
            raise ToolError(f"MCP server {name!r} needs a command")
        args = config.get("args", [])
        if not isinstance(args, list) or not all(isinstance(arg, str) for arg in args):
            raise ToolError(f"MCP server {name!r} args must be a string array")
        self.name = name
        self.timeout = float(config.get("timeout", 30))
        self.process = subprocess.Popen(
            [command, *args],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            env={**os.environ, **config.get("env", {})},
        )
        assert self.process.stdin is not None and self.process.stdout is not None
        import io

        self.process.stdin = io.TextIOWrapper(
            self.process.stdin, encoding="utf-8", newline="\n", write_through=True
        )
        self.process.stdout = io.TextIOWrapper(self.process.stdout, encoding="utf-8", newline=None)
        self._lines: queue.Queue[str | None] = queue.Queue()
        self._next_id = 0
        threading.Thread(target=self._read, daemon=True).start()
        try:
            self.request(
                "initialize",
                {
                    "protocolVersion": "2025-06-18",
                    "capabilities": {},
                    "clientInfo": {"name": "Veritas-Harness", "version": __version__},
                },
            )
            self._send({"jsonrpc": "2.0", "method": "notifications/initialized"})
        except Exception:
            self.close()
            raise

    def _read(self) -> None:
        assert self.process.stdout is not None
        for line in self.process.stdout:
            self._lines.put(line)
        self._lines.put(None)

    def _send(self, message: dict[str, Any]) -> None:
        assert self.process.stdin is not None
        try:
            self.process.stdin.write(json.dumps(message, separators=(",", ":")) + "\n")
            self.process.stdin.flush()
        except (BrokenPipeError, OSError) as exc:
            raise ToolError(f"MCP server {self.name!r} is not accepting requests") from exc

    def request(self, method: str, params: dict[str, Any]) -> dict[str, Any]:
        self._next_id += 1
        request_id = self._next_id
        self._send({"jsonrpc": "2.0", "id": request_id, "method": method, "params": params})
        while True:
            try:
                line = self._lines.get(timeout=self.timeout)
            except queue.Empty:
                raise ToolError(f"MCP server {self.name!r} timed out on {method}") from None
            if line is None:
                raise ToolError(f"MCP server {self.name!r} closed stdio during {method}")
            try:
                message = json.loads(line)
            except json.JSONDecodeError:
                continue
            if message.get("id") != request_id:
                continue
            if "error" in message:
                error = message["error"]
                raise ToolError(f"MCP {method} failed: {error.get('message', error)}")
            result = message.get("result")
            if not isinstance(result, dict):
                raise ToolError(f"MCP {method} returned no result object")
            return result

    def tools(self) -> list[dict[str, Any]]:
        tools = self.request("tools/list", {}).get("tools", [])
        if not isinstance(tools, list):
            raise ToolError(f"MCP server {self.name!r} returned an invalid tool list")
        return tools

    def call(self, name: str, arguments: dict[str, Any]) -> str:
        result = self.request("tools/call", {"name": name, "arguments": arguments})
        content = result.get("content", [])
        text = "\n".join(
            str(block.get("text", ""))
            for block in content
            if isinstance(block, dict) and block.get("type") == "text"
        )
        if result.get("isError"):
            raise ToolError(text or f"MCP tool {name!r} failed")
        return text or json.dumps(result.get("structuredContent", result), ensure_ascii=False)

    def close(self) -> None:
        if self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait()


def load_mcp_tools(
    path: str | Path, registry: ToolRegistry | None = None
) -> tuple[ToolRegistry, list[MCPClient]]:
    """Start configured servers and register their tools as ``mcp__server__tool``."""
    source = Path(path)
    try:
        config = json.loads(source.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ToolError(f"cannot read MCP config {source}: {exc}") from exc
    servers = config.get("mcpServers")
    if not isinstance(servers, dict):
        raise ToolError(f"MCP config {source} needs an 'mcpServers' object")
    registry = registry or ToolRegistry()
    clients: list[MCPClient] = []
    try:
        for server_name, server_config in servers.items():
            client = MCPClient(server_name, server_config)
            clients.append(client)
            for spec in client.tools():
                remote_name = str(spec["name"])
                local_name = f"mcp__{server_name}__{remote_name}"
                local_name = re.sub(r"[^A-Za-z0-9_-]", "_", local_name)
                schema = spec.get("inputSchema") or {"type": "object", "properties": {}}
                properties = dict(schema.get("properties") or {})
                for key in schema.get("required", []):
                    if key in properties:
                        properties[key] = {**properties[key], "required": True}
                registry.register(
                    Tool(
                        name=local_name,
                        description=f"[MCP {server_name}] {spec.get('description', remote_name)}",
                        parameters=properties,
                        handler=lambda args, _ctx, c=client, n=remote_name: c.call(n, args),
                    )
                )
    except Exception:
        for client in clients:
            client.close()
        raise
    return registry, clients


def close_mcp(agent: Any) -> None:
    for client in getattr(agent, "mcp_clients", []):
        client.close()
