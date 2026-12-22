## Summary

Describe the problem and the change in a few sentences.

## Verification

List the commands or tests you ran.

```text
python -m pytest -q
ruff check . && ruff format --check .
```

## Notes for reviewers

Call out design trade-offs, new dependency decisions (runtime dependencies should stay at zero), or follow-up work.

## Checklist

- [ ] Tests added or updated for behavior changes
- [ ] Documentation updated for user-facing changes
- [ ] No secrets, real API keys, or private session logs included
- [ ] Commit is signed off under the project's contribution rules