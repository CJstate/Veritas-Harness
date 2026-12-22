<p align="center">
  <img src="assets/banner.svg" alt="Veritas-Harness — a zero-dependency, replayable, tamper-evident coding-agent harness" width="100%">
</p>

<p align="center">
  <a href="https://github.com/CJstate/Veritas-Harness/actions/workflows/ci.yml"><img src="https://github.com/CJstate/Veritas-Harness/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI"></a>
  <img src="https://img.shields.io/badge/Python-3.10%20%7C%203.11%20%7C%203.12%20%7C%203.13-3776ab?logo=python&logoColor=white" alt="Python 3.10 to 3.13">
  <img src="https://img.shields.io/badge/runtime%20dependencies-0-2dd4bf" alt="Zero runtime dependencies">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-22c55e" alt="MIT License"></a>
  <a href="https://github.com/CJstate/Veritas-Harness/releases"><img src="https://img.shields.io/github/v/release/CJstate/Veritas-Harness?display_name=tag&color=818cf8" alt="Latest release"></a>
</p>

<p align="center">
  <strong>Run an AI coding agent. Record a hash-chained proof of what it did. Replay the tool side offline, byte-for-byte.</strong><br>
  Pure Python standard library · no LangChain, no LiteLLM, no hidden runtime dependencies.
</p>

<p align="center">
  <a href="#quickstart"><strong>Quickstart</strong></a> ·
  <a href="#the-30-second-tamper-demo"><strong>Tamper demo</strong></a> ·
  <a href="#how-replay-works"><strong>How replay works</strong></a> ·
  <a href="#documentation"><strong>Docs</strong></a> ·
  <a href="https://cjstate.github.io/Veritas-Harness/"><strong>Website</strong></a>
</p>

---

## Why Veritas-Harness?

Most agent frameworks ask you to trust a transcript. Veritas gives you evidence you can re-run.

- **Tamper-evident session logs.** Every JSONL event includes the SHA-256 of the previous event, forming an append-only hash chain. Editing one logged byte is detectable.
- **Byte-level tool replay.** `veritas replay` feeds the recorded assistant turns back through the real agent loop — no model, no network — re-executes the tools, and compares each result's SHA-256 with the recording.
- **Zero runtime dependencies.** The entire harness, MCP client, provider adapters, policy layer, and file tooling use the Python standard library. The whole execution path is small enough to audit in one sitting.
- **Fail closed.** A broken chain stops replay before any tool runs. A changed file or changed command output produces a non-zero exit code.
- **Real agent loop, not a toy.** OpenAI-compatible and Anthropic providers, streaming, tool-call groups, workspace policy modes, encoding-safe file edits, and stdio MCP tools all flow into the same evidence log.

<p align="center">
  <img src="assets/demo.svg" alt="Terminal demo: veritas demo, veritas verify, and veritas replay reproducing every hash" width="92%">
</p>

## Quickstart

Requires Python 3.10+. There is nothing else to install at runtime.

```bash
git clone https://github.com/CJstate/Veritas-Harness.git
cd Veritas-Harness
python -m pip install -e .
```

Pre-built wheels and source archives are attached to [GitHub Releases](https://github.com/CJstate/Veritas-Harness/releases).

Run the offline demo — no API key, no network, no MCP server required:

```bash
veritas demo --dir ./.veritas-demo --session-dir ./.sessions
veritas verify .sessions/session-*.jsonl
veritas replay .sessions/session-*.jsonl -C ./.veritas-demo
```

Then run a real task against any supported provider:

```bash
export DEEPSEEK_API_KEY=sk-...
veritas run "add a regression test for the GBK decode path" \
  --provider deepseek \
  --session .sessions/fix-gbk.jsonl
```

`python -m veritas` is equivalent to `veritas`. Existing `hui` imports remain available for compatibility.

### Command surface

| Command | What it does |
| --- | --- |
| `veritas demo` | Run a real tool loop with a scripted provider and write a session log. |
| `veritas run "<task>"` | Run one prompt against a provider. Use `--session PATH` to choose the log path, `--json` for a machine-readable summary. |
| `veritas verify SESSION [--json]` | Check the hash chain and summarize a session **without executing tools**. Exit `0` if intact, `1` if tampered or unreadable. |
| `veritas replay SESSION` | Verify the chain, re-execute the recorded tools, and compare fresh tool-result hashes. `--json` for CI; `--list` to inspect the plan. |
| `veritas sessions` | List recent session logs in the session directory. |
| `veritas` | Interactive REPL with `/help`, `/tools`, `/mode`, `/cost`, `/session`, `/compact`, `/exit`. |

## The 30-second tamper demo

```bash
python demo_tamper.py
```

This records a real tool run, edits one byte of a recorded tool result while leaving its hash untouched, invokes the actual `veritas replay` command, and checks the exit code:

```text
1. Recorded and verified a real tool run.
2. Changing one recorded tool result without updating its hash...
3. Running: veritas replay <tampered-session>
[ERROR] REPLAY MISMATCH DETECTED! The session log is not authentic.
REPLAY MISMATCH - tamper-evident log verification failed: event 3 content does not match its hash
Demo complete: Veritas rejected the modified session log.
```

The same check is available without re-executing anything:

```console
$ veritas verify .sessions/session-20261222-194429.jsonl
session sess_61350f57faff36fc: 13 event(s), 4 tool call(s), 10 message(s)
VERIFIED — hash chain intact (head=6456c71884f61538, stop=end_turn)
```

## How replay works

```mermaid
flowchart LR
    A[Prompt] --> B[Agent loop]
    B -->|model deltas| C[Provider]
    B -->|tool calls| D[Tool registry]
    D --> E["Built-in tools<br/>and stdio MCP"]
    B -->|"messages, args,<br/>result hashes"| F[(Hash-chained<br/>JSONL session)]
    F --> G[veritas verify]
    F --> H[veritas replay]
    H --> D
    D --> I{Fresh SHA-256<br/>matches recording?}
    I -->|yes| J[exit 0 · REPLAY OK]
    I -->|no| K[exit 1 · REPLAY MISMATCH]
```

Each session is a JSONL file where every event carries `seq`, `ts`, `kind`, `data`, `prev_hash`, and `hash`:

```json
{"seq":0,"ts":"2026-12-22T11:44:29Z","kind":"start","data":{"session_id":"sess_6135…","workspace":"/tmp/demo"},"prev_hash":"000…","hash":"3f1c…"}
{"seq":6,"ts":"2026-12-22T11:44:29Z","kind":"tool_result","data":{"id":"call_…","name":"run_command","arguments":{"command":"python hello_veritas.py"},"content":"exit_code=0\n--- stdout ---\nhello from Veritas","sha256":"81d0abcf6103…","ok":true,"duration_ms":622},"prev_hash":"b17e…","hash":"c93d…"}
```

1. `veritas verify` (and the first step of `veritas replay`) recomputes every event's sequence, `prev_hash`, and content hash.
2. Replay serves the recorded assistant turns through the real agent loop with the recorded workspace and tool registry.
3. Every fresh tool result is hashed and compared to the recorded `sha256`. Any mismatch, missing call, or chain error exits non-zero.

**The honest guarantee.** Replay proves that the deterministic tool half of a recorded run can be re-executed and verified against the log. The hash chain is unkeyed: it detects editing and accidental corruption, but it is not a cryptographic signature against an attacker who can rewrite the whole log and recompute every hash. Use signed external storage or notarization when that threat is in scope. Nondeterministic tools are reported as mismatches rather than presented as reproducible. See [`docs/replay-format.md`](docs/replay-format.md) for the full format and threat model.

## Bring your own provider

| Preset | Endpoint | Environment variable |
| --- | --- | --- |
| `deepseek` | `https://api.deepseek.com/v1` | `DEEPSEEK_API_KEY` |
| `openai` | `https://api.openai.com/v1` | `OPENAI_API_KEY` |
| `anthropic` | `https://api.anthropic.com/v1` | `ANTHROPIC_API_KEY` |
| `glm` | `https://open.bigmodel.cn/api/paas/v4` | `GLM_API_KEY` |
| `qwen` | DashScope compatible mode | `DASHSCOPE_API_KEY` |
| `ollama` | `http://localhost:11434/v1` | *(none — localhost skips the key check)* |

Anything else works with `--base-url`, `--model`, and `--api-key` (or `HUI_BASE_URL`, `HUI_MODEL`, `HUI_API_KEY`). See [`docs/providers.md`](docs/providers.md).

## Minimal, auditable MCP support

Place `mcp_config.json` beside your working directory, or pass `--mcp-config PATH`:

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

```bash
veritas run "use the local echo tool" --provider deepseek --mcp-config mcp_config.json
```

Veritas starts each server over stdio, performs MCP initialization, calls `tools/list`, and registers remote tools as `mcp__<server>__<tool>`. Their names, arguments, content, and content hashes enter the same hash-chained `tool_result` events. The client intentionally covers newline-delimited stdio JSON-RPC — no HTTP transport, resources, prompts, or auth flows.

## Permissions

| Mode | Reads | Writes | Commands |
| --- | --- | --- | --- |
| `read-only` | anywhere | refused | refused |
| `workspace-write` *(default)* | anywhere | workspace + temp only | allowed; destructive patterns need approval |
| `danger-full-access` | anywhere | anywhere | allowed |

The policy gate covers common destructive filesystem, privilege, force-push, package-publish, and pipe-to-shell patterns. Commands are invoked through argv, never `shell=True`. MCP servers are local processes explicitly configured by the operator; their tools are not a filesystem sandbox.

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
| `hui/replay.py` | Integrity verification, offline tool replay, and mismatch reports. |
| `hui/loop.py` | Stream → execute → record → compact, with atomic tool-call groups. |

## Design trade-offs

Veritas is deliberately narrow. It is a full tool loop with evidence, not a multi-agent platform:

- No MCP HTTP transport, resources, prompts, subagents, web fetch, or IDE integration.
- No Windows/macOS OS-level sandbox; policy is enforced in-process.
- No provider-specific prompt tuning.
- Pre-1.0 interfaces may evolve; the session format is documented so changes are explicit.
- Nondeterministic commands will not reproduce byte-for-byte. Use deterministic tasks or the file tools in replay tests.

## Documentation

- [Architecture](docs/architecture.md) — module map, loop invariants, and event flow.
- [Session format and threat model](docs/replay-format.md) — event chain, verification algorithm, guarantees, and limits.
- [Providers and MCP](docs/providers.md) — presets, environment variables, and local MCP setup.
- [Roadmap](docs/roadmap.md) — where the project is going and how to help.
- [Changelog](CHANGELOG.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Citation](CITATION.cff)

## Development

```bash
python -m pip install -e ".[dev]"
python -m pytest -q          # 148 offline tests, including a real local MCP stdio server
ruff check . && ruff format --check .
python demo_tamper.py
python -m build
```

The tests use scripted model providers and never require network access or API keys. CI runs on Linux and Windows across Python 3.10–3.13 plus macOS on Python 3.12, records and replays a real session on every run, and builds and installs the wheel outside the source tree.

## License

MIT © 2026 CJstate. Written from scratch; no code copied from any other agent project.

---

Building an LLM evaluation pipeline? Pair Veritas with [EvalGuard](https://github.com/CJstate/EvalGuard) — a zero-dependency, stderr-aware regression gate for `lm-evaluation-harness` results.