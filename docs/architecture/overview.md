# XRAY architecture

These diagrams describe the implementation in this repository. They are documentation assets, not output from `code-xray map` or a claim that XRAY resolves relationships between components. The editable `.dot` sources are alongside this page; Graphviz is needed only to regenerate the SVGs.

## System context

![System context showing local scan, inspect and map paths, remote Git scan through a temporary archive, RPM queries, and report output.](../assets/diagrams/system-context.svg)

[Graphviz source](system-context.dot)

`scan` accepts a local file, directory, or supported HTTPS Git clone URL. Remote scanning uses a temporary shallow, default-branch clone and materializes ordinary files using `git archive`; cleanup follows inspection. Limits bound materialized content, not the network download or Git object database. `inspect` and `map` require local directories. RPM inspection queries the system `rpm` command and does not install the package or run scriptlets. `map` is terminal-only; scan, inspect, and RPM support JSON.

## Engineering evidence collection

![Engineering inspection from a local directory through a bounded inventory and path, TOML, source-comment, and JSON checks into registry-backed findings.](../assets/diagrams/inspection-pipeline.svg)

[Graphviz source](inspection-pipeline.dot)

Engineering inspection recognizes selected file paths, root `pyproject.toml` declarations, Python SPDX comments, and bounded JSON markers for specified SBOM and provenance formats. The registry supplies rule descriptions and limitations. Findings record a domain, observation, path, optional key, method, and limitation; some observations include line numbers, rather than a separate line field. Warnings and skipped-content counts qualify coverage. A marker or declaration does not establish hosted protections, successful execution, authenticity, or publication. See the [inspection guide](../inspection-guide.md#engineering-inspection) for supported formats and limits.

## Package checks and artifact transfer

[![Source revision leading separately to CI and security, a package verification and artifact transfer rehearsal, and a tag-triggered draft release with maintainer review.](../assets/diagrams/release-assurance.svg)](../assets/diagrams/release-assurance.svg)

Select the diagram to view it at full size.

[Graphviz source](release-assurance.dot)

The rehearsal builds and verifies packages, records expected filenames, sizes, and SHA-256 digests in the producer, then checks the transferred files in a consumer. The manifest and files originate from the same workflow run. This supports transfer integrity, not independent provenance or producer trust. The separate `v*` tag-triggered release workflow builds distributions and creates a draft; publication remains a maintainer action. Read the [artifact assurance record](../artifact-assurance.md) for the workflow scope and historical evidence. Passing a pull request rehearsal does not mean the tag-triggered release job ran.

Regenerate from the repository root with Graphviz installed:

```bash
for name in system-context inspection-pipeline release-assurance; do
  dot -Tsvg "docs/architecture/$name.dot" -o "docs/assets/diagrams/$name.svg"
done
```
