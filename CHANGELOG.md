# Changelog

## Unreleased

## 0.2.0 — 2026-12-04

- Run `code-xray inspect TARGET` for a terminal overview of a local checkout’s engineering practices, or `code-xray inspect TARGET --json` for a versioned report. Each finding points to the local file or TOML declaration that supports it.
- **Contributor note.** Development and CI now pin eight direct tools and enforce a 70% branch-aware coverage floor across Python 3.11–3.15. Weekly dependency checks and contributor templates support ongoing maintenance.

## 0.1.0 — 2026-12-03

- Package the existing 0.1.0 scanner as `obversary-xray` with a `code-xray` console command.
- Add offline test coverage reporting, quality and security checks, distribution verification, and a tag-triggered GitHub draft-release workflow.
