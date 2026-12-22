# Roadmap

Veritas-Harness aims to be the smallest credible answer to: *"Can I prove what this AI agent actually did, and re-run the evidence later?"*

## Now (v0.2)

- Zero-dependency streaming agent loop with OpenAI-compatible and Anthropic providers.
- Hash-chained JSONL sessions with byte-level tool replay.
- `veritas verify` for fast integrity checks without tool execution.
- `veritas run --session PATH` for predictable CI log paths.
- Stdlib MCP stdio client whose calls share the evidence log.
- Cross-platform CI on Linux and Windows (Python 3.10–3.13) and macOS (Python 3.12).

## Next

- **Keyed session seals.** Optional HMAC signing of the chain head with an operator-supplied key, documented as an additive layer over the existing unkeyed chain.
- **Replay bundles.** Export a session plus referenced workspace files and a manifest as a portable archive for offline verification.
- **Richer replay reports.** Per-tool timing deltas and a compact JUnit renderer for CI systems.
- **MCP replay registry wiring.** Let `veritas replay` load `--mcp-config` so MCP sessions replay from the CLI without custom code.
- **Signed release artifacts.** Publish wheels and checksums for every tagged release.

## Later

- Pluggable policy hooks for team-specific approval flows.
- Optional structured event schema export (JSON Schema) for downstream auditors.
- More deterministic fixtures and integration examples for common coding tasks.

## How to help

Pick an item from **Next**, open an issue to discuss the design, and send a focused pull request. Issues labeled `good first issue` are scoped to be completed in one sitting. See [CONTRIBUTING.md](../CONTRIBUTING.md).