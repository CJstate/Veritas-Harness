# Veritas-Harness

**A zero-dependency AI Agent harness that proves your runs are byte-level reproducible and tamper-evident.**

```console
$ veritas demo                       # no API key needed
$ veritas run "fix the failing test" --provider deepseek
$ veritas replay .sessions/session-20261006-114248.jsonl
$ python demo_tamper.py              # watch tampering get caught
```

[![CI](https://github.com/CJstate/Veritas-Harness/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/CJstate/Veritas-Harness/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.10%20%7C%203.11%20%7C%203.12%20%7C%203.13-blue)
![Runtime dependencies](https://img.shields.io/badge/runtime%20dependencies-0-brightgreen)
![License](https://img.shields.io/badge/license-MIT-green)

Veritas runs a tool loop against OpenAI-compatible or Anthropic endpoints, records a
hash-chained JSONL session, and re-executes the recorded tool calls without a model or network.
It ships with an auditable stdlib-only MCP client: external tool calls enter the same evidence log.

## Why Veritas?

**Compliance auditors** need evidence, not screenshots. A session records the exact arguments and
SHA-256 of every tool result. Replaying it compares fresh hashes against the recording; changing
one logged byte breaks the chain. The result is a compact, inspectable trail of what an agent did.

**AI-security researchers** can test whether an agent run really reproduced, whether a tool result
changed, and whether an MCP call was faithfully recorded. The replay path fails closed on a broken
hash chain instead of executing a modified transcript.

**Academics** get a small, reproducible experiment harness: no model call is needed to repeat the
recorded tool half of a run, and no opaque dependency stack sits between the protocol and the log.
The entire runtime uses the Python standard library, minimizing supply-chain exposure and making
the execution path practical to review.

| Invariant | What it means in practice |
| --- | --- |
| **Zero runtime dependencies** | Pure standard library. `pip install` pulls in no runtime packages. |
| **Tamper-evident evidence** | Every JSONL event includes the previous event's SHA-256. Replay verifies the chain before executing tools. |
| **Byte-level tool replay** | Every fresh tool result is compared against the recorded SHA-256, with a non-zero exit on mismatch. |
| **Minimal MCP integration** | Stdio JSON-RPC initialization, `tools/list`, namespaced tool registration, and ordinary tamper-evident call receipts. |
| **Encoding and newline safety** | UTF-8, locale encoding, and Latin-1 fallback; edits preserve CRLF/LF and UTF-8 BOMs. |
| **Policy before actuators** | Workspace containment, permission modes, and approval hooks for destructive commands. |

## The 30-Second Tamper Demo

From a source checkout, run:

```console
$ python demo_tamper.py
1. Recorded and verified a real tool run.
2. Changing one recorded tool result without updating its hash...
3. Running: veritas replay <tampered-session>
[ERROR] REPLAY MISMATCH DETECTED! The session log is not authentic.
REPLAY MISMATCH - tamper-evident log verification failed: event 3 content does not match its hash
Demo complete: Veritas rejected the modified session log.
```

The terminal error is red. The demo runs a real offline task, edits its JSONL using Python,
invokes the actual `veritas replay` command, and checks its exit code. Its temporary workspace is
removed afterwards. No API key or MCP server is required.

## Quickstart

```console
$ python -m pip install -e .
$ veritas demo --dir ./demo
workspace: /home/you/demo
  [ok] todo_write (0 ms)
  [ok] write_file (5 ms)
  [ok] run_command (399 ms)
      exit_code=0
      --- stdout ---
      hello from Veritas
  [ok] todo_write (0 ms)
session: .sessions/session-20261006-114248.jsonl

$ veritas replay .sessions/session-20261006-114248.jsonl -C ./demo
session sess_a95027c539eb83e5: 5 recorded assistant turn(s), 4 tool call(s)
ok     0 todo_write   recorded=5c56e32cc806 replayed=5c56e32cc806
ok     1 write_file   recorded=06e47d7cd0de replayed=06e47d7cd0de
ok     2 run_command  recorded=5d82fb714802 replayed=5d82fb714802
ok     3 todo_write   recorded=78bbc7c4924c replayed=78bbc7c4924c
REPLAY OK — every tool result reproduced its recorded hash (stop=end_turn)

$ export DEEPSEEK_API_KEY=sk-...
$ veritas run "add a regression test for the GBK decode path" --provider deepseek
$ veritas            # REPL: /help /tools /mode /cost /compact /exit
```

`python -m veritas` is equivalent to the `veritas` command. Existing `hui` imports remain available
for compatibility.

## Minimal MCP support

Place an ordinary `mcp_config.json` beside your working directory, or pass `--mcp-config PATH`:

```json
{
  "mcpServers": {
    "local": {
      "command": "python",
      "args": ["path/to/your_stdio_server.py"]
    }
  }
}
```

```console
$ veritas run "use the local echo tool" --provider deepseek --mcp-config mcp_config.json
```

Veritas starts each configured server over stdio, performs MCP initialization, calls `tools/list`,
and exposes remote tools as `mcp__<server>__<tool>`. Calls use the agent's normal `ToolRegistry`;
their names, arguments, content, and content hashes are stored in the session's hash-chained
`tool_result` events. This intentionally small client supports newline-delimited stdio JSON-RPC,
not HTTP transports, MCP resources, prompts, or authentication flows.

## The replay guarantee

A session log is JSONL, one event per line, each event carrying the hash of the previous one:

```json
{"seq":0,"ts":"2026-10-06T03:42:48Z","kind":"start","data":{"session_id":"sess_a950…","workspace":"/home/you/demo"},"prev_hash":"000…","hash":"3f1c…"}
{"seq":6,"ts":"2026-10-06T03:42:48Z","kind":"tool_result","data":{"id":"call_…","name":"run_command","arguments":{"command":"python hello_veritas.py"},"content":"exit_code=0\n--- stdout ---\nhello from Veritas","sha256":"5d82fb714802…","ok":true,"duration_ms":399},"prev_hash":"b17e…","hash":"c93d…"}
```

`veritas replay` first verifies every event's sequence, previous hash, and content hash. It then
feeds the recorded assistant turns through the real loop and compares each fresh tool result's
SHA-256. Editing one logged byte breaks the chain; changing a file a tool read produces a result
mismatch. A broken chain is rejected **before** tool execution.

The guarantee covers the deterministic tool half of a recorded run and the integrity of its
unkeyed hash chain. It is not a cryptographic signature or proof against an attacker who can
rewrite the whole log and recompute every hash; use signed external storage when that threat is
in scope. Nondeterministic tools will be reported rather than presented as reproducible.

## Architecture

| Module | Responsibility |
| --- | --- |
| `hui/common.py` | Messages, tool calls, stream events, token estimation, and hashing. |
| `hui/providers.py` | OpenAI-compatible, Anthropic, and deterministic scripted providers. |
| `hui/tools.py` | `ToolRegistry` plus eight built-in filesystem, command, and todo tools. |
| `hui/mcp.py` | Stdlib-only stdio MCP lifecycle, discovery, calls, and tool adaptation. |
| `hui/policy.py` | Permission modes, workspace containment, and command approval. |
| `hui/fileio.py` | Encoding-safe I/O, newline preservation, and unified diffs. |
| `hui/session.py` | Hash-chained JSONL events, replay scripts, and `verify()`. |
| `hui/replay.py` | Integrity checking, offline tool replay, and mismatch reports. |
| `hui/loop.py` | Stream → execute → record → compact, with atomic tool-call groups. |

## Providers

| Preset | Endpoint | Key |
| --- | --- | --- |
| `deepseek` | `https://api.deepseek.com/v1` | `DEEPSEEK_API_KEY` |
| `openai` | `https://api.openai.com/v1` | `OPENAI_API_KEY` |
| `anthropic` | `https://api.anthropic.com/v1` | `ANTHROPIC_API_KEY` |
| `glm` | `https://open.bigmodel.cn/api/paas/v4` | `GLM_API_KEY` |
| `qwen` | DashScope compatible mode | `DASHSCOPE_API_KEY` |
| `ollama` | `http://localhost:11434/v1` | *(none — localhost skips the key check)* |

Anything else: `--base-url` + `--model` + `--api-key` (or `HUI_BASE_URL`, `HUI_MODEL`, `HUI_API_KEY`).

## Permissions

| Mode | Reads | Writes | Commands |
| --- | --- | --- | --- |
| `read-only` | anywhere | refused | refused |
| `workspace-write` *(default)* | anywhere | workspace + temp only | allowed, destructive patterns need approval |
| `danger-full-access` | anywhere | anywhere | allowed |

The gate covers common destructive filesystem, privilege, force-push, package-publish, and
pipe-to-shell patterns. Commands are invoked through argv, never `shell=True`. MCP servers are
local processes explicitly configured by the operator; their tools are not a filesystem sandbox.

## Non-goals

- No MCP HTTP transport, resources, prompts, subagents, web fetch, or IDE integration.
- No Windows/macOS OS-level sandbox; the policy is enforced in-process.
- No provider-specific prompt tuning.
- Pre-1.0 interface stability is not promised.

## Development

```console
$ python -m pip install -e . pytest ruff
$ python -m pytest -q          # offline, including a real local MCP stdio server
$ ruff check . && ruff format --check .
$ python demo_tamper.py
$ python -m build
```

The tests use scripted model providers and never require network access or API keys.

## License

MIT © 2026 CJstate. Written from scratch; no code copied from any other agent project.

---

Want to ensure your evaluation metrics don't randomly drop? Check out
[EvalGuard](https://github.com/CJstate/EvalGuard), the zero-dependency, stderr-aware regression
gate for `lm-evaluation-harness` results.
