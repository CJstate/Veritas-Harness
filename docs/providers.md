# Providers and MCP

## Provider presets

`--provider NAME` selects a preset. Environment variables can override the endpoint or model.

| Preset | Default endpoint | Default model | API key variable |
| --- | --- | --- | --- |
| `deepseek` | `https://api.deepseek.com/v1` | `deepseek-chat` | `DEEPSEEK_API_KEY` |
| `openai` | `https://api.openai.com/v1` | `gpt-4o-mini` | `OPENAI_API_KEY` |
| `anthropic` | `https://api.anthropic.com/v1` | `claude-sonnet-4-5` | `ANTHROPIC_API_KEY` |
| `glm` | `https://open.bigmodel.cn/api/paas/v4` | `glm-4.5` | `GLM_API_KEY` |
| `qwen` | `https://dashscope.aliyuncs.com/compatible-mode/v1` | `qwen-plus` | `DASHSCOPE_API_KEY` |
| `ollama` | `http://127.0.0.1:11434/v1` | `qwen3:8b` | `OLLAMA_API_KEY` (optional for localhost) |

### Custom OpenAI-compatible server

```bash
export HUI_PROVIDER=openai
export HUI_BASE_URL=http://127.0.0.1:8000/v1
export HUI_MODEL=my-local-model
export HUI_API_KEY=not-needed
veritas run "list the files" --session .sessions/local.jsonl
```

Or on one command:

```bash
veritas run "explain this repo" \
  --base-url http://127.0.0.1:8000/v1 \
  --model my-local-model \
  --api-key local-key
```

CLI flags override environment variables, which override preset defaults.

### Scripted provider (no network)

Tests and `veritas demo` use `ScriptedProvider`, which yields pre-built turns. It is available only through the Python API:

```python
from hui import TextDelta
from hui.providers import ScriptedProvider

provider = ScriptedProvider.text("hello from a deterministic provider")
```

## MCP over stdio

Veritas includes a deliberately small MCP client built on the standard library. It speaks newline-delimited JSON-RPC over stdio, performs `initialize`, calls `tools/list`, and invokes `tools/call`.

### Configuration

Create `mcp_config.json` in the workspace (auto-detected) or pass `--mcp-config PATH`:

```json
{
  "mcpServers": {
    "echo": {
      "command": "python",
      "args": ["tests/mcp_echo_server.py"]
    }
  }
}
```

Fields supported per server: `command` (required), `args` (string array), `env` (optional map merged over the parent environment), and `timeout` (seconds, default `30`). Relative paths resolve from the current process directory.

### Run

```bash
veritas run "call the echo tool with hello" \
  --provider deepseek \
  --mcp-config mcp_config.json \
  --session .sessions/mcp.jsonl
```

Remote tools appear as `mcp__<server>__<tool>`. Their calls go through the same `ToolRegistry`, so the session records the tool name, arguments, content, SHA-256, `ok` flag, and duration exactly like built-in tools.

### Scope and limitations

- Newline-delimited JSON-RPC over stdio only (no HTTP/SSE transport).
- No MCP resources, prompts, sampling, or authentication flows.
- Server processes are trusted local programs; Veritas does not sandbox them.
- MCP server startup/tool errors are surfaced as tool failures or `ToolError` from the CLI.

## Replay with MCP

Replay uses `default_registry()` by default. To replay a session that called MCP tools, supply a registry that includes the same server tools, or extend the CLI in `hui/cli.py` to pass your configured registry. Built-in tool sessions replay out of the box.