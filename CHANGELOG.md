# Changelog

All notable changes to Veritas-Harness are documented here. Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versions use [Semantic Versioning](https://semver.org/).

## [0.2.0] - 2026-12-22

### Added

- `veritas verify SESSION [--json]` checks a session's hash chain and prints a structured summary without executing any tools. Empty logs and logs that do not start with a `start` event are rejected.
- `veritas run --session PATH` writes a run to an explicit session path, which makes CI artifacts deterministic.
- `VerificationReport` and `verify_session()` public Python API in `hui.replay`.
- Documentation set: architecture, replay format and threat model, provider/MCP guide, roadmap, contribution and security policies.
- GitHub release workflow with wheel/sdist artifacts and checksums.
- Project website and repository issue/PR templates.

### Changed

- README rewritten around the proof-first workflow with command reference, replay diagram, and an explicit honest-guarantee section.
- Packaging metadata adds project URLs, broader classifiers, dev extras, and reproducible sdist contents.
- CI matrix updated and `veritas verify` is part of the replay-guarantee job.

## [0.1.2] - 2026-11-01

### Added

- Rebrand to Veritas-Harness, `veritas` command, tamper demo, and basic stdio MCP support.
- Encoding-safe file editing, policy modes, replay hash comparison, and cross-platform tests.

## [0.1.1] - 2026-10-11

### Fixed

- `--provider` now selects the named preset instead of crashing.
- Tests build locale fixtures from text the runner code page can encode.

## [0.1.0] - 2026-10-06

### Added

- Initial dependency-free replayable coding agent loop (`hui` package), scripted provider, tool registry, session JSONL log, and offline replay.

[0.2.0]: https://github.com/CJstate/Veritas-Harness/releases/tag/v0.2.0
[0.1.2]: https://github.com/CJstate/Veritas-Harness/releases/tag/v0.1.2
[0.1.1]: https://github.com/CJstate/Veritas-Harness/releases/tag/v0.1.1
[0.1.0]: https://github.com/CJstate/Veritas-Harness/releases/tag/v0.1.0