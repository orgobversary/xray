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

[Quickstart](#quickstart) · [Demo](#demo) · [Capabilities](#capabilities) · [Architecture](#architecture) · [Inspection guide](https://github.com/orgobversary/xray/blob/main/docs/inspection-guide.md) · [Releases](https://github.com/orgobversary/xray/releases)

## Quickstart

Clone XRAY and run it with Python 3.11 or newer; no installation is needed.

```bash
git clone https://github.com/orgobversary/xray.git
cd xray
```

Replace the examples below with your own targets. Remote scanning needs Git and an HTTPS repository **clone URL**. GitHub, GitLab, Codeberg, and other HTTPS Git hosts can be used.

### Enter through the terminal menu

```bash
python3 code_xray.py
# Or, after installing XRAY:
code-xray
```

With interactive input and output, launching without arguments opens the
Bruce Banner orb and numbered menu. Choose Scan, Inspect, Map, or RPM, enter a
target, and press Enter after the report to return. Map offers groups, folders,
and Python imports; RPM offers a file or installed-package query. Help, version,
and quit are available from the same screen.

Open it explicitly with `code-xray menu`, or use `code-xray menu --color never`
for plain output. Narrow and short terminals use a compact layout. The menu
uses only Python's standard library; its artwork ships inside XRAY.
See the [terminal menu guide](docs/terminal-menu.md) for controls and boundaries.

### Use direct commands

```bash
# A remote Git repository
python3 code_xray.py scan https://HOST/OWNER/REPOSITORY.git

# A local project: begin with a map, then inspect its source
python3 code_xray.py map /path/to/project
python3 code_xray.py scan /path/to/project

# An RPM file (requires the system rpm command)
python3 code_xray.py rpm /path/to/package.rpm
```

## Demo

This walkthrough maps a local [Robinshood](https://github.com/orgobversary/robinshood) checkout, scans its remote repository, and queries a Fedora GNU Hello RPM. The results are observations, not proof of execution or package trust. [Recreate the recording](https://github.com/orgobversary/xray/blob/main/docs/demos/README.md).

![XRAY terminal walkthrough showing setup, a project map, a remote scan, and an RPM query.](docs/assets/demos/robinshood.gif)

## Capabilities

| Command and target | Evidence and boundaries |
| --- | --- |
| `menu`: interactive terminal | A numbered entry point for the existing commands. Nothing is inspected until you select an action and supply its target. |
| `scan`: local file, directory, or HTTPS Git clone URL | Source inventory, syntax and text clues, dependencies, and entry points. No execution trace or resolved call graph. Remote scans use the default branch. |
| `inspect`: local directory | Engineering declarations, lockfile paths, SPDX declarations, and selected SBOM and provenance markers. Findings do not verify hosted settings, signatures, authenticity, or publication. |
| `rpm`: RPM file or installed package | Metadata, requirements, payload paths, and scriptlet text. Requires the system `rpm` command; does not install packages or run scriptlets. |
| `map`: local directory | Role groups, folders, and Python imports with source lines. Roles are name-based clues; imports are unresolved AST declarations. Terminal output only. |

## Architecture

[![XRAY system context: local file and directory inspection, temporary remote Git scanning, RPM queries, and report output.](https://raw.githubusercontent.com/orgobversary/xray/main/docs/assets/diagrams/system-context.svg)](https://github.com/orgobversary/xray/blob/main/docs/assets/diagrams/system-context.svg)

Select the diagram to view it at full size.

The [architecture overview](https://github.com/orgobversary/xray/blob/main/docs/architecture/overview.md) includes the engineering inspection pipeline and the package verification and artifact-transfer diagrams, with editable Graphviz sources. Graphviz is a documentation-development tool; XRAY does not require it. Graph exports and other future work are described in the [roadmap](https://github.com/orgobversary/xray/blob/main/ROADMAP.md), not presented as existing capabilities.

## Evidence and limits

XRAY inspects targets as data: it does not import target modules, execute target code, install inspected packages, or run RPM scriptlets. Findings include evidence and limitations; a filename, declaration, syntax match, or document marker does not prove execution, configuration enforcement, signature validity, provenance, or publication.

Inspection is bounded and excludes common generated directories, credential-like filenames, and symlinks. Remote limits apply after cloning, not to the Git download or object database. Reports may contain sensitive text; review them before sharing. See the [inspection guide](https://github.com/orgobversary/xray/blob/main/docs/inspection-guide.md) for limits, exclusions, and warnings.

## Project materials

- [Inspection guide](https://github.com/orgobversary/xray/blob/main/docs/inspection-guide.md) — usage, output, supported observations, and limitations.
- [Robinshood walkthrough](https://github.com/orgobversary/xray/blob/main/docs/terminal-demonstrations.md) — inspect project configuration and Python imports.
- [Architecture](https://github.com/orgobversary/xray/blob/main/docs/architecture/overview.md) — system context, inspection pipeline, and package assurance.
- [Artifact assurance](https://github.com/orgobversary/xray/blob/main/docs/artifact-assurance.md) — transfer rehearsal evidence and limitations.
- [Security](https://github.com/orgobversary/xray/blob/main/SECURITY.md), [contributing](https://github.com/orgobversary/xray/blob/main/CONTRIBUTING.md), and [roadmap](https://github.com/orgobversary/xray/blob/main/ROADMAP.md).
- [Original ASCII branding](https://github.com/orgobversary/xray/blob/main/docs/assets/branding/original-ascii.md) and [MIT license](https://github.com/orgobversary/xray/blob/main/LICENSE).

Repository and image links require network access and follow `main`, so their content can change.
