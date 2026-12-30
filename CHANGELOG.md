# Changelog

## Unreleased

- Add a Bruce Banner ANSI entry menu for interactive no-argument launches and
  `code-xray menu`. Route numbered choices through the existing scan, inspect,
  map, and RPM commands, with map-view and RPM-source choices. Keep direct CLI,
  JSON, and saved-report behavior; use compact and ASCII fallbacks where needed.

## 0.3.0 — 2026-12-20

- Explore local projects with `code-xray map`, including compact inferred groups, group details, a folder view, and Python import declarations with file and line evidence. Map output is terminal-only; file roles are heuristics and imports are not resolved or confirmed to run.
- Discover six dependency lockfile names, SPDX declarations, selected SPDX and CycloneDX JSON markers, and SLSA provenance v1 in-toto statement markers during local engineering inspection. Findings retain evidence and limitations; the discovery does not verify content integrity, schemas, signatures, authenticity, or claims. Engineering findings and inventory counts may increase, and method values now include `toml_value`, `source_comment`, and `json_fields`, while the existing schema version and fields remain unchanged.
- Move contributor tools, CI, security audits and release verification to uv with locked development dependencies and separately constrained release builds. The public development extra and dependency-free runtime remain available.
- Document XRAY's visual identity, inspection guide, architecture diagrams, and reproducible synthetic terminal demonstrations. Improve the release assurance diagram for narrower displays.
- Add a non-publishing artifact-transfer rehearsal that checks the expected distribution names, sizes, and SHA-256 digests. The producer supplies both the manifest and files, so this does not establish independent provenance. Update pinned GitHub Actions used by the existing workflows.

## 0.2.0 — 2026-12-04

- Run `code-xray inspect TARGET` for a terminal overview of a local checkout’s engineering practices, or `code-xray inspect TARGET --json` for a versioned report. Each finding points to the local file or TOML declaration that supports it.
- **Contributor note.** Development and CI now pin eight direct tools and enforce a 70% branch-aware coverage floor across Python 3.11–3.15. Weekly dependency checks and contributor templates support ongoing maintenance.

## 0.1.0 — 2026-12-03

- Package the existing 0.1.0 scanner as `obversary-xray` with a `code-xray` console command.
- Add offline test coverage reporting, quality and security checks, distribution verification, and a tag-triggered GitHub draft-release workflow.
