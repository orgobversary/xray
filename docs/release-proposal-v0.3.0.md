# Proposed XRAY v0.3.0 release

**Status: draft for maintainer review.** This document is a proposal, not a release record. The working candidate version is `0.3.0`, based on main commit `a557a3a639f73985cc5f8b2499439123119c118f`; verify the exact candidate commit and its checks before release. No tag, draft release, publication, or repository setting is authorized by this document.

## Proposed release summary

XRAY adds a local project map for exploring unfamiliar codebases. Start with a compact, name-based overview, then inspect a group, a folder tree, or Python import declarations with their source paths and lines. Choose `--all` for a longer detail view. The map reads targets as data; role groups are heuristics and imports are neither resolved nor confirmed to run.

Engineering inspection also discovers six recognized dependency lockfile names, SPDX declarations, selected SPDX and CycloneDX SBOM JSON markers, and SLSA provenance v1 in-toto statement markers. Each finding keeps its evidence and limitation. Lockfiles are identified by filename; JSON matches are structural markers. XRAY does not validate document schemas or verify signatures, authenticity, provenance claims, or installed dependencies. Existing engineering schema-version-1 fields are retained; additional findings and inventory counts can change, and consumers may encounter the additional method values `toml_value`, `source_comment`, and `json_fields`.

Contributor workflows now use uv with locked development dependencies. The runtime remains dependency-free. Isolated release builds constrain setuptools separately; editable-install build requirements are outside the project lock, and builds are not guaranteed byte reproducible.

Documentation now includes the visual identity, an inspection guide, architecture diagrams, and reproducible synthetic terminal demonstrations. A non-publishing artifact-transfer rehearsal verifies distribution filenames, sizes, and SHA-256 digests. Its manifest and artifacts come from the same producer workflow, so the rehearsal establishes transfer integrity rather than independent provenance.

## Changelog audit

Compared the first-parent history from tag `v0.2.0` to the merged PR #27 baseline (`a557a3a639f73985cc5f8b2499439123119c118f`). The proposed Unreleased entries summarize the following merged work:

| Merged PRs | Change | Proposed changelog coverage |
| --- | --- | --- |
| [#17](https://github.com/orgobversary/xray/pull/17), [#18](https://github.com/orgobversary/xray/pull/18), [#19](https://github.com/orgobversary/xray/pull/19), [#20](https://github.com/orgobversary/xray/pull/20) | Lockfile, SPDX declaration, SBOM marker, and provenance marker discovery | Engineering evidence bullet |
| [#21](https://github.com/orgobversary/xray/pull/21), [#22](https://github.com/orgobversary/xray/pull/22), [#23](https://github.com/orgobversary/xray/pull/23), [#24](https://github.com/orgobversary/xray/pull/24) | Overview, group, folder, and Python import map views | Map bullet |
| [#27](https://github.com/orgobversary/xray/pull/27) | uv dependency management, CI, security and release verification migration | Contributor tooling bullet |
| [#25](https://github.com/orgobversary/xray/pull/25) | Visual identity, README, guide, and architecture diagrams | Documentation bullet |
| [#14](https://github.com/orgobversary/xray/pull/14) | Non-publishing artifact-transfer rehearsal and assurance record | Artifact rehearsal bullet |
| [#12](https://github.com/orgobversary/xray/pull/12), [#11](https://github.com/orgobversary/xray/pull/11), [#10](https://github.com/orgobversary/xray/pull/10), [#9](https://github.com/orgobversary/xray/pull/9) | Pinned checkout, setup-python, upload-artifact, and download-artifact action updates | Workflow maintenance sentence |

PR #26 merged the synthetic terminal demonstrations, release preparation, and a more compact assurance diagram. Recheck the eventual committed candidate before finalizing release notes. The Unreleased section has not been renamed to a release or assigned a date.

## Distribution metadata assessment

`pyproject.toml` embeds `README.md` as the long description. Images use public raw GitHub URLs and repository links follow `main`; network access is required and targets can change as main evolves. The distribution allowlist remains unchanged. Rendering and `twine check` alone do not verify link reachability.

## Release preparation boundaries

Before any release, separately approve and verify the exact candidate commit, version change, tests, hosted checks, package inventory and reproducibility, release notes, tag, and publication. The artifact rehearsal is a non-publishing check and does not prove that the tag-triggered release workflow has run. See [artifact assurance](artifact-assurance.md). The changelog release date, PR merge, tag, and release remain separate maintainer decisions.
