# Contributing

Start with an issue describing the smallest reproducible workflow, the skill version and the expected decision. Use synthetic data only. For vulnerabilities follow [SECURITY.md](SECURITY.md).

1. Reproduce the finding with the affected skill's quick start and add a failing command-line test in its tests folder. Check the exit code, JSON result and file state.
2. Keep each skill independent, offline and compatible with Python 3.10+. Preserve explicit write modes and exclusive creation. Document any changed assumptions or input fields.
3. From the skill folder run `python3 -B -m unittest discover -s tests -v`. From the repository root run `python3 -B tools/release.py .local/pr-check` with a new destination. Add intentional package files to the allowlist in tools/release.py.
4. Update CHANGELOG.md and open a focused pull request. Include the synthetic failure, before and after behavior, tests run and remaining risks. Keep local logs and generated archives out of commits.

Maintainers should reproduce reports, distinguish defects from scope requests, review any changed file access and require passing isolated checks before merge. Close issues with the relevant fix or a documented reason. Contributions are submitted under this repository's MIT license.
