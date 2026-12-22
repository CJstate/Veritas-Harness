# Session format and threat model

This document describes exactly what a Veritas session log contains and what `veritas verify` / `veritas replay` prove.

## File layout

A session is a UTF-8 JSONL file with one JSON object per line and a trailing newline. Each line is a `SessionEvent`:

```json
{
  "seq": 6,
  "ts": "2026-12-22T11:44:29Z",
  "kind": "tool_result",
  "data": {
    "id": "call_...",
    "name": "run_command",
    "arguments": {"command": "python hello_veritas.py"},
    "content": "exit_code=0\n--- stdout ---\nhello from Veritas",
    "sha256": "81d0abcf6103...",
    "ok": true,
    "duration_ms": 622
  },
  "prev_hash": "b17e...",
  "hash": "c93d..."
}
```

| Field | Meaning |
| --- | --- |
| `seq` | Zero-based contiguous event index. |
| `ts` | UTC timestamp with second precision (`YYYY-MM-DDTHH:MM:SSZ`). |
| `kind` | One of `start`, `message`, `tool_result`, `usage`, `note`, `stop`. |
| `data` | Kind-specific payload. |
| `prev_hash` | `hash` of the previous event, or 64 zeros for `seq = 0` (`GENESIS = "0" * 64`). |
| `hash` | Hash of the canonical payload, as defined below. |

### Event kinds

- `start`: `session_id` plus metadata such as `workspace`.
- `message`: serialized assistant, user, or system message, including tool calls.
- `tool_result`: call receipt with raw arguments, textual result content, `sha256(content)`, `ok`, and duration.
- `usage`: token counters for one model turn.
- `note`: free-form annotation added through `Session.note`.
- `stop`: terminal reason such as `end_turn`, `max_steps`, or `error`.

## Hash formula

Let `body = dumps({seq, ts, kind, data, prev_hash})`, where `dumps` is canonical compact JSON:

```python
json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
```

Then:

```text
hash = SHA-256( UTF-8( prev_hash + "\n" + body ) )
```

`sha256_text` encodes text with `utf-8` and `surrogatepass`, then hex-encodes the digest. Tool result receipts use the same `sha256_text` over the exact textual `content` field.

## Verification algorithm (`veritas verify`)

`Session.verify()` walks events in file order and checks, for every event `i`:

1. The log is non-empty and event `0` is a `start` event. An empty or truncated header is rejected.
2. `event.seq == i`
3. `event.prev_hash == previous_hash` (starting from `GENESIS`)
4. Recomputing `SessionEvent.chain(seq, kind, data, prev_hash, ts=event.ts).hash` equals `event.hash`

The command reports `VERIFIED` and exits `0` only when every check passes. A malformed line, unreadable JSON, broken chain, missing sequence number, or content edit returns `INVALID` and exits `1`. Missing file returns exit `2`.

`veritas verify` never executes a tool and never needs the workspace. It is safe to run on an archived log before deciding whether to replay.

## Replay algorithm (`veritas replay`)

1. Load the session and run the same chain verification. A broken chain stops before tools execute.
2. Convert assistant messages and their recorded receipts into a recorded script (`Session.script()`).
3. Rebuild the user prompt and feed the scripted assistant turns through the real `Agent` loop with the recorded workspace (or `-C/--workspace`) and the chosen policy mode. Replay defaults to `danger-full-access`; pass `--mode` to change it.
4. For each fresh `ToolOutcome`, compare `sha256(content)` with the next recorded receipt's `expected` hash. Record `ok` or `DIFF` per call.
5. Exit `0` only when every expected call ran and matched. Missing calls, extra failures, or any hash mismatch return exit `1`.

Replay does not call an LLM. It proves the recorded tool half of a run is reproducible under the same inputs and tool implementations. If a file changed, a command prints different output, or a tool call is skipped, replay says so.

## What the guarantee covers

- **Integrity of the log against local edits.** Changing any event payload, timestamp, sequence, or link without recomputing the chain is caught.
- **Byte-level tool reproducibility.** Fresh tool results are compared to the recorded `sha256`; the comparison is exact.
- **Fails closed.** Chain verification happens before execution; a mismatch produces a non-zero exit code.
- **Evidence of MCP calls.** Remote tools use the same `ToolRegistry` and receipt structure, so their content hashes are recorded and replayed identically.

## What it does not cover

- **Unkeyed hash chains are not signatures.** Anyone who can rewrite the whole file can recompute every hash. Notarize the chain head hash in signed external storage (a transparency log, a signed release artifact, or a timestamping service) if you need protection against that attacker.
- **Nondeterministic tools.** Time, randomness, network responses, and system differences can legitimately produce different tool output. Veritas reports those as mismatches instead of calling them reproducible.
- **Policy bypass.** The permission modes are in-process guardrails, not an OS-level sandbox. Running untrusted code or managing hostile MCP servers requires isolation outside Veritas.
- **Model behavior.** Replay does not prove the model would produce the same text again; it replays the recorded assistant turns and checks the deterministic tool receipts.

## Verifying in CI

```bash
veritas verify .sessions/run.jsonl --json > verify.json
veritas replay .sessions/run.jsonl -C .workspace --json > replay.json
```

Both commands return non-zero on failure. `verify.json` exposes `ok`, `events`, `tool_calls`, `stop_reason`, `head_hash`, and `error`; `replay.json` exposes `ok`, `integrity_error`, `steps`, and per-step recorded/replayed hashes.