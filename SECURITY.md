# Security Policy

## Supported versions

Security fixes are applied to the latest release on `main`.

## Reporting a vulnerability

Please do **not** open a public issue for a suspected vulnerability. Use GitHub's private vulnerability reporting:

1. Open the repository's **Security** tab.
2. Click **Report a vulnerability**.
3. Include a description, reproduction steps, affected version/commit, and impact.

If private reporting is unavailable, open a minimal issue asking the maintainer for a private contact channel without disclosing exploit details.

## Scope and threat model

Veritas is an in-process agent harness with permission modes, not an OS-level sandbox. Relevant security reports include:

- Hash-chain or replay checks that can be bypassed without detection
- Workspace policy escapes in built-in file or command tools
- Command approval bypasses in `workspace-write` mode
- Session log injection or malformed-input crashes that hide integrity failures
- MCP stdio client issues that execute unintended operations
- Supply-chain issues in packaging or CI

Known and documented limits are not vulnerabilities by themselves:

- The session hash chain is unkeyed and cannot stop an attacker who can rewrite the entire log and recompute all hashes.
- Policy enforcement is in-process; running untrusted commands or MCP servers requires external isolation.
- Nondeterministic tools can produce replay mismatches.

See [docs/replay-format.md](docs/replay-format.md) for the detailed threat model.

## Disclosure process

We aim to acknowledge reports within 72 hours, agree on a remediation timeline, and credit reporters in the release notes unless they prefer otherwise. Please allow reasonable time for a fix before public disclosure.