# Proposed XRAY v0.3.0 release

**Status: draft for maintainer review.** This document is a proposal, not a release record. The current source and package version remain `0.2.0`. No tag, draft release, publication, or repository setting is authorized by this document.

## Proposed release summary

XRAY adds a local project map for exploring unfamiliar codebases. Start with a compact, name-based overview, then inspect a group, a folder tree, or Python import declarations with their source paths and lines. Choose `--all` for a longer detail view. The map reads targets as data; role groups are heuristics and imports are neither resolved nor confirmed to run.

Engineering inspection also discovers six recognized dependency lockfile names, SPDX declarations, selected SPDX and CycloneDX SBOM JSON markers, and SLSA provenance v1 in-toto statement markers. Each finding keeps its evidence and limitation. Lockfiles are identified by filename; JSON matches are structural markers. XRAY does not validate document schemas or verify signatures, authenticity, provenance claims, or installed dependencies. Existing engineering schema-version-1 fields are retained; additional findings and inventory counts can change, and consumers may encounter the additional method values `toml_value`, `source_comment`, and `json_fields`.

Documentation now includes the visual identity, an inspection guide, architecture diagrams, and reproducible synthetic terminal demonstrations. A non-publishing artifact-transfer rehearsal verifies distribution filenames, sizes, and SHA-256 digests. Its manifest and artifacts come from the same producer workflow, so the rehearsal establishes transfer integrity rather than independent provenance.

## Changelog audit

Compared the first-parent history from tag `v0.2.0` to the merged PR #25 baseline (`b662c26ce2160e67698fbb2c6a1f655352f88ed4`). At that baseline, `CHANGELOG.md` had an empty Unreleased section. The proposed Unreleased entries summarize the following merged work:

| Merged PRs | Change | Proposed changelog coverage |
| --- | --- | --- |
| [#17](https://github.com/orgobversary/xray/pull/17), [#18](https://github.com/orgobversary/xray/pull/18), [#19](https://github.com/orgobversary/xray/pull/19), [#20](https://github.com/orgobversary/xray/pull/20) | Lockfile, SPDX declaration, SBOM marker, and provenance marker discovery | Engineering evidence bullet |
| [#21](https://github.com/orgobversary/xray/pull/21), [#22](https://github.com/orgobversary/xray/pull/22), [#23](https://github.com/orgobversary/xray/pull/23), [#24](https://github.com/orgobversary/xray/pull/24) | Overview, group, folder, and Python import map views | Map bullet |
| [#25](https://github.com/orgobversary/xray/pull/25) | Visual identity, README, guide, and architecture diagrams | Documentation bullet |
| [#14](https://github.com/orgobversary/xray/pull/14) | Non-publishing artifact-transfer rehearsal and assurance record | Artifact rehearsal bullet |
| [#12](https://github.com/orgobversary/xray/pull/12), [#11](https://github.com/orgobversary/xray/pull/11), [#10](https://github.com/orgobversary/xray/pull/10), [#9](https://github.com/orgobversary/xray/pull/9) | Pinned checkout, setup-python, upload-artifact, and download-artifact action updates | Workflow maintenance sentence |

This working diff additionally proposes terminal demonstrations and a more compact assurance diagram; they are not part of the merged baseline. Run the audit again against the eventual release candidate before finalizing release notes. The Unreleased section has not been renamed to a release or assigned a date.

## Distribution metadata assessment

`pyproject.toml` embeds `README.md` as the long description. The local `0.2.0` wheel includes that Markdown in `METADATA`, but the exact wheel and source-distribution inventory intentionally does not include the `docs/` tree. Running `readme-renderer` with Markdown support on the wheel's description produced HTML retaining relative `docs/...` references for the banner, system diagram, and documentation links; successful rendering and `twine check` do not establish that their targets are reachable. An extracted source distribution also lacks those documentation assets. The [Python Packaging User Guide](https://packaging.python.org/en/latest/guides/making-a-pypi-friendly-readme/) says repository-relative image paths do not work on PyPI and recommends publicly accessible direct HTTPS image URLs.

A future release should decide how to serve package-description assets and links: for example, use stable public raw image URLs and explicit repository URLs for documentation, or deliberately change and re-review the distribution-content contract. If using GitHub URLs, verify the exact referenced commit or release is publicly reachable before publication and consider how links behave offline. This assessment does not change the README's asset strategy or package allowlist. No PyPI upload or live rendering test has been performed.

## Release preparation boundaries

Before any release, separately approve and verify the exact candidate commit, version change, tests, hosted checks, package inventory and reproducibility, release notes, tag, and publication. The artifact rehearsal is a non-publishing check and does not prove that the tag-triggered release workflow has run. See [artifact assurance](artifact-assurance.md). The actual version bump, changelog release date, commit, PR merge, tag, and release remain separate maintainer decisions.
