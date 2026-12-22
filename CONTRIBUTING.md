# Contributing to Veritas-Harness

Thanks for helping make agent runs verifiable. Veritas is intentionally small and dependency-free; focused, well-tested changes are the best way to contribute.

## Good first contributions

- Add a deterministic fixture or replay test for a tool edge case.
- Improve docs with a minimal reproducible example.
- Pick an item from [docs/roadmap.md](docs/roadmap.md) and open an issue first for anything larger than a bug fix.

## Development setup

```bash
git clone https://github.com/CJstate/Veritas-Harness.git
cd Veritas-Harness
python -m pip install -e ".[dev]"
python -m pytest -q
ruff check . && ruff format --check .
python demo_tamper.py
python -m build
```

Tests must be offline: use `ScriptedProvider` and temporary directories, never real API keys or network calls.

## Pull request checklist

- [ ] Tests pass locally: `python -m pytest -q`
- [ ] Lint and formatting pass: `ruff check . && ruff format --check .`
- [ ] New behavior is covered by a test
- [ ] User-facing changes update `README.md` and/or `docs/`
- [ ] No AI attribution or generated footers in commits or PR descriptions; sign off with `Signed-off-by: Your Name <you@users.noreply.github.com>`
- [ ] Keep runtime dependencies at zero unless there is a compelling, documented reason

## Commit and PR style

Use a short imperative subject, for example:

- `feat: add verify command for session hash chains`
- `fix: handle malformed JSONL without a traceback`
- `docs: document replay threat model`

Describe the problem, the change, and how you verified it. Do not include secrets, real API keys, or private session logs in issues or pull requests.

## Reporting bugs

Use the bug report issue template and include:

1. Python version and OS
2. Exact command or minimal code snippet
3. Expected vs actual result
4. Whether the session log can be shared (redact paths and content first)

For security issues, follow [SECURITY.md](SECURITY.md) instead of opening a public issue.