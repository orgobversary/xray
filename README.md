<p align="center">
  <img src="https://raw.githubusercontent.com/orgobversary/xray/main/docs/assets/branding/xray-banner.png" alt="XRAY — Inspect first, never execute" width="100%" />
</p>

# XRAY

[![CI](https://github.com/orgobversary/xray/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/orgobversary/xray/actions/workflows/ci.yml)
[![Security](https://github.com/orgobversary/xray/actions/workflows/security.yml/badge.svg?branch=main)](https://github.com/orgobversary/xray/actions/workflows/security.yml)
[![Release](https://img.shields.io/github/v/release/orgobversary/xray)](https://github.com/orgobversary/xray/releases)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-8be9fd)
[![License](https://img.shields.io/github/license/orgobversary/xray)](https://github.com/orgobversary/xray/blob/main/LICENSE)

**Read-only source, engineering, and RPM inspection.** Find evidence for navigating an unfamiliar project without executing its code. XRAY is a Python 3.11+ CLI with no runtime dependencies, AI service, API key, or server.

[Quickstart](#quickstart) · [Capabilities](#capabilities) · [Architecture](#architecture) · [Inspection guide](https://github.com/orgobversary/xray/blob/main/docs/inspection-guide.md) · [Releases](https://github.com/orgobversary/xray/releases)

## Quickstart

Clone XRAY and inspect a synthetic project. The example creates source text; XRAY reads it without running it.

```bash
git clone https://github.com/orgobversary/xray.git
cd xray
xray_demo=$(mktemp -d)
printf 'import os\n\ndef greet():\n    return "hello"\n' > "$xray_demo/example.py"
printf '[tool.ruff]\n' > "$xray_demo/pyproject.toml"
python3 code_xray.py scan "$xray_demo" --section symbols
python3 code_xray.py inspect "$xray_demo"
python3 code_xray.py map "$xray_demo" --view imports
```

The scan reports `greet` from the Python syntax tree, inspect reports the Ruff declaration, and the map lists `example.py:1` as an import declaration. These observations do not establish that a function or import runs.

To install the `code-xray` command from this checkout:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install .
.venv/bin/code-xray --version
```

This installs XRAY itself, not the project being inspected. The distribution package is named `obversary-xray`. See the [inspection guide](https://github.com/orgobversary/xray/blob/main/docs/inspection-guide.md) for installation, remote scan examples, flags, and report handling.

## Capabilities

| Command and target | Evidence and boundaries |
| --- | --- |
| `scan`: local file, directory, or HTTPS Git clone URL | Source inventory, syntax and text clues, dependencies, and entry points. No execution trace or resolved call graph. Remote scans use the default branch. |
| `inspect`: local directory | Engineering declarations, lockfile paths, SPDX declarations, and selected SBOM and provenance markers. Findings do not verify hosted settings, signatures, authenticity, or publication. |
| `rpm`: RPM file or installed package | Metadata, requirements, payload paths, and scriptlet text. Requires the system `rpm` command; does not install packages or run scriptlets. |
| `map`: local directory | Role groups, folders, and Python imports with source lines. Roles are name-based clues; imports are unresolved AST declarations. Terminal output only. |

Examples:

```bash
code-xray scan . --section imports
code-xray inspect . --json
code-xray map . --group tests
code-xray map . --view folders
code-xray map . --view imports --all
code-xray rpm ./some-package.rpm
```

`scan`, `inspect`, and `rpm` also support JSON output. `-o PATH` creates a report only if the output path does not already exist. See the [inspection guide](https://github.com/orgobversary/xray/blob/main/docs/inspection-guide.md) for supported formats, defaults, exclusions, and limitations.

## Architecture

[![XRAY system context: local file and directory inspection, temporary remote Git scanning, RPM queries, and report output.](https://raw.githubusercontent.com/orgobversary/xray/main/docs/assets/diagrams/system-context.svg)](https://github.com/orgobversary/xray/blob/main/docs/assets/diagrams/system-context.svg)

Select the diagram to view it at full size.

The [architecture overview](https://github.com/orgobversary/xray/blob/main/docs/architecture/overview.md) includes the engineering inspection pipeline and the package verification and artifact-transfer diagrams, with editable Graphviz sources. Graphviz is a documentation-development tool; XRAY does not require it. Graph exports and other future work are described in the [roadmap](https://github.com/orgobversary/xray/blob/main/ROADMAP.md), not presented as existing capabilities.

## Evidence and limits

XRAY inspects targets as data: it does not import target modules, execute target code, install inspected packages, or run RPM scriptlets. Findings include evidence and limitations; a filename, declaration, syntax match, or document marker does not prove execution, configuration enforcement, signature validity, provenance, or publication.

The default inventory is bounded to 5,000 files, 256 KiB per file, and 32 MiB of scanned content. Warnings and skipped-content counts matter when interpreting results. Common generated folders, lockfiles in standalone scans, credential-like names, and symlinks are excluded; `.gitignore` is not interpreted. Remote limits apply after cloning, not to the Git download or object database. Reports may contain sensitive text; review them before sharing. XRAY does not upload reports.

## Project materials

- [Inspection guide](https://github.com/orgobversary/xray/blob/main/docs/inspection-guide.md) — usage, output, supported observations, and limitations.
- [Terminal demonstrations](https://github.com/orgobversary/xray/blob/main/docs/terminal-demonstrations.md) — reproducible synthetic map and engineering examples.
- [Architecture](https://github.com/orgobversary/xray/blob/main/docs/architecture/overview.md) — system context, inspection pipeline, and package assurance.
- [Artifact assurance](https://github.com/orgobversary/xray/blob/main/docs/artifact-assurance.md) — transfer rehearsal evidence and limitations.
- [Security](https://github.com/orgobversary/xray/blob/main/SECURITY.md), [contributing](https://github.com/orgobversary/xray/blob/main/CONTRIBUTING.md), and [roadmap](https://github.com/orgobversary/xray/blob/main/ROADMAP.md).
- [Original ASCII branding](https://github.com/orgobversary/xray/blob/main/docs/assets/branding/original-ascii.md) and [MIT license](https://github.com/orgobversary/xray/blob/main/LICENSE).

Repository and image links require network access and follow `main`, so their content can change.
