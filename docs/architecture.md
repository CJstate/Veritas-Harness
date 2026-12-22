# Architecture

Veritas-Harness is a small streaming tool loop wrapped in an append-only evidence log. The design goal is that every layer between a model's tool call and the recorded result is inspectable without reading a dependency tree: the runtime is pure Python 3.10+ standard library.

## End-to-end flow

```mermaid
sequenceDiagram
    autonumber
    participant U as User / CLI
    participant A as Agent loop
    participant P as Provider
    participant T as Tool registry
    participant S as Session JSONL
    participant R as Replay engine

    U->>A: prompt (+ workspace, policy mode)
    A->>S: append user message
    loop until end_turn / max_steps / error
        A->>P: messages + tool schemas
        P-->>A: text / reasoning deltas + tool calls
        A->>S: append assistant message
        A->>T: execute each tool call
        T-->>A: content, ok flag, duration
        A->>S: append tool_result with SHA-256(content)
        A->>S: append usage
    end
    A->>S: append stop
    U->>R: veritas verify / replay SESSION
    R->>S: recompute hash chain (fail closed)
    R->>T: re-execute recorded calls
    R->>R: compare fresh SHA-256 with recorded receipt
```

## Modules

| Module | Responsibility | Key invariants |
| --- | --- | --- |
| `hui/common.py` | Messages, tool calls, stream events, token estimates, canonical JSON (`dumps`), `sha256_text`. | Canonical JSON uses `sort_keys=True` and compact separators so hashes are stable across platforms. |
| `hui/providers.py` | OpenAI-compatible + Anthropic adapters, preset lookup, `ScriptedProvider` for deterministic tests. | Streaming deltas never write to the session; only the final assembled message does. |
| `hui/loop.py` | `Agent.run`: stream, execute tools, record, budget, repeat. | A tool-call group is recorded atomically per step; every model turn and tool result enters the session. |
| `hui/tools.py` | `ToolRegistry`, `ToolContext`, eight built-in tools: `read_file`, `write_file`, `edit_file`, `glob_files`, `grep_files`, `list_dir`, `run_command`, `todo_write`. | Commands run with argv, never `shell=True`; file operations pass encoding/newline-safe helpers. |
| `hui/policy.py` | Three permission modes and command approval hooks. | Policy is enforced before the tool actuator runs. |
| `hui/fileio.py` | Encoding detection, BOM/newline-preserving writes, unified diffs. | Edits preserve CRLF/LF and BOMs; failures fall back to safe encodings. |
| `hui/session.py` | Event model, append-only JSONL writer, `messages()`, `script()`, `verify()`, `summary()`. | Event `seq` is contiguous from `0`; `prev_hash` links to the previous event; `hash` covers the canonical payload. |
| `hui/replay.py` | `verify_session`, `replay_session`, `RecordedProvider`, `ReplayReport`, `VerificationReport`. | Chain verification precedes tool execution; every expected tool call must produce a matching hash. |
| `hui/mcp.py` | Stdlib-only stdio JSON-RPC MCP client. | Remote tools are namespaced `mcp__<server>__<tool>` and return through the ordinary tool receipt path. |
| `hui/cli.py` | `run`, `demo`, `verify`, `replay`, `sessions`, and the interactive REPL. | Exit codes: `0` ok, `1` integrity/replay mismatch, `2` usage or input error, `3` provider error. |

## Agent loop invariants

1. **Record what happened, not what was streamed.** Streaming deltas are for UI only. The assembled assistant message is what gets appended to the session.
2. **Every tool call gets a receipt.** The receipt stores the call id, tool name, raw arguments, textual result content, `sha256(content)`, success flag, and duration.
3. **Results are rebuilt from receipts.** `Session.messages()` reconstructs tool messages from `tool_result` events, so a resumed transcript matches what the model saw without storing content twice.
4. **Compaction is visible.** When the working transcript exceeds `max_tokens`, old step groups are replaced by a system note; the session still retains the full history.
5. **Replay reuses the real loop.** `replay_session` constructs an `Agent` with a `RecordedProvider` and the same registries/policy rather than calling tools directly. Replay is therefore a test of the harness path, not a parallel implementation.

## Policy boundary

The permission modes (`read-only`, `workspace-write`, `danger-full-access`) are an in-process guardrail, not an OS sandbox. Workspace containment checks resolved paths, destructive command patterns require approval, and MCP servers are explicitly configured local processes. Read [Security](../SECURITY.md) and [Replay format and threat model](replay-format.md) before treating a session log as a security boundary.

## Extension points

- **New tools:** register a `Tool` in `ToolRegistry`; receipts and replay support it automatically if execution is deterministic.
- **New providers:** implement the streaming interface used by `Agent` (yield `TextDelta`, `ReasoningDelta`, `ToolCallReady`, and `StopEvent`).
- **MCP servers:** drop a compatible `mcp_config.json` next to the workspace or pass `--mcp-config`.
- **External verification:** consume `veritas verify SESSION --json`; the JSON report includes the chain head hash, counts, and error details.