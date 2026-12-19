# Contributing

Use Python 3.11 or 3.12 in an isolated environment.

```bash
pip install -e '.[dev]'
python -m pytest -q
python -m build
python -m twine check dist/*
```

Read the [architecture decisions](docs/decisions/0001-package-and-runtime.md) and [implementation plan](docs/implementation-plan.md). Keep user-data access scoped, preserve compatibility with existing data, and add tests for regressions and new security boundaries. Use real local implementations; test doubles are appropriate in tests.

Keep model weights, credentials, databases, generated artifacts and personal documents out of version control. Review new code and model/dataset licenses before proposing dependencies. Report security findings using SECURITY.md.

Contributions to the original project code use the Apache 2.0 license. Third-party materials retain their own license conditions.
