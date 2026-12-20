# Developing Code X-Ray

Install uv 0.12.7 and use CPython 3.11 or newer (CI covers 3.11–3.15; packaging and security use 3.12). From a fresh checkout:

```bash
uv sync --locked --all-groups --extra dev --python 3.12
source .venv/bin/activate
pre-commit install
ruff check .
ruff format --check .
mypy code_xray.py
coverage run -m unittest discover -s tests -v
coverage report -m
python -m unittest discover -s checks -p test_artifact_manifest.py -v
bandit -ll code_xray.py
bash scripts/check-release.sh
git diff --check
```

The offline suite uses temporary files, a local Git fixture, and mocked RPM queries. For changes to findings, check both CLI entry points and document effects on report consumers. Keep formatting edits separate from changes to scanner behavior.

## Reproducing the security checks

Use the activated development environment above and a full Git clone. Bandit checks the scanner at medium severity and above. Audit the installed development dependencies and scan Git history with Gitleaks 8.24.3 on PATH.

```bash
requirements=$(mktemp)
UV_PROJECT_ENVIRONMENT=/tmp/xray-audit-env uv sync --locked --all-groups --extra dev --python 3.12
uv pip freeze --python /tmp/xray-audit-env/bin/python --exclude obversary-xray > "$requirements"
pip-audit --strict --no-deps -r "$requirements"
uv export --locked --all-groups --extra dev --no-emit-project --no-hashes --no-header --no-annotate -o "$requirements"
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

Review dependency and GitHub Actions update PRs individually. Check upstream changes, confirm action references remain full commit SHAs, then run the existing matrix and packaging checks. For a scheduled Security failure, identify the failing tool and affected revision, reproduce its command, and record the fix and successful rerun. Follow SECURITY.md for sensitive findings.

For each release, record the reviewed PR head, merged main SHA and checks, tag target, draft workflow URL, artifact names and SHA-256 digests. Obtain separate maintainer approval for merge, tag and publication. Download both draft assets, compare their SHA-256 digests with the verified artifacts, then install and exercise the downloaded wheel in a clean environment before publication.

The eight direct CI tool versions are pinned in dependency groups; `uv.lock` records the resolved graph for supported interpreters. The public `dev` extra remains available. Update the groups and lock together, review dependency changes, and run the supported matrix and security checks. The former `constraints/ci.txt` has been removed after its CI consumers migrated; the generic detector for that path remains available to inspected projects. Isolated builds use the separately pinned setuptools in `constraints/build.txt`; this is outside the project lock and must be reviewed and audited separately.
