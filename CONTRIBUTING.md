# Developing Code X-Ray

Use Python 3.11 or newer. From a fresh checkout run the following commands.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -c constraints/ci.txt -e '.[dev]'
pre-commit install
ruff check .
ruff format --check .
mypy code_xray.py
coverage run -m unittest discover -s tests -v
coverage report -m
bandit -ll code_xray.py
bash scripts/check-release.sh
git diff --check
```

The offline suite uses temporary files, a local Git fixture, and mocked RPM queries. For changes to findings, check both CLI entry points and document effects on report consumers. Keep formatting edits separate from changes to scanner behavior.

## Reproducing the security checks

Use the activated development environment above and a full Git clone. Bandit checks the scanner at medium severity and above. Audit the installed development dependencies and scan Git history with Gitleaks 8.24.3 on PATH.

```bash
requirements=$(mktemp)
python -m pip freeze --exclude obversary-xray > "$requirements"
pip-audit --strict --no-deps -r "$requirements"
gitleaks git --redact --no-banner .
```

CI runs the offline suite on CPython 3.11 through 3.15 and requires at least 70% branch-aware coverage. The package and security jobs use Python 3.12.

## Reviewing a release

1. Start from a clean checkout of the candidate. Review the changelog, security limits, CI matrix, and security workflow results. Check that the module version matches the intended tag.
2. Run the commands above. The release script builds a wheel and source archive, rebuilds a second wheel from the archive, checks the distribution file lists and metadata, and installs both wheels in separate temporary environments. It compares their scan output and overwrite behavior with the standalone script. The verified direct artifacts are copied to `dist/`.
3. When a maintainer pushes a `vX.Y.Z` tag, the release workflow repeats package verification and checks the installed distribution version against the tag. A separate job attaches the checked wheel and source archive to a GitHub release draft.
4. Inspect the attached files and generated release notes before publishing the draft. The draft workflow has no package-index upload step.

## Maintenance

Review weekly pip and GitHub Actions update PRs individually. Check upstream changes, confirm action references remain full commit SHAs, then run the existing matrix and packaging checks. For a scheduled Security failure, identify the failing tool and affected revision, reproduce its command, and record the fix and successful rerun. Follow SECURITY.md for sensitive findings.

For each release, record the reviewed PR head, merged main SHA and checks, tag target, draft workflow URL, artifact names and SHA-256 digests. Obtain separate maintainer approval for merge, tag and publication. Download both draft assets, compare their SHA-256 digests with the verified artifacts, then install and exercise the downloaded wheel in a clean environment before publication.

The CI constraints pin direct development tools only. Transitive packages and isolated build requirements resolve independently. Refresh pins in a dedicated PR, record a clean installation, and verify the supported matrix, security checks, and both distribution builds.
