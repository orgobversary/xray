# XRAY roadmap

The published local-first 0.1.0 release preserves report schema 1. Remote archive reads have a single 30-second deadline. Offline tests cover a complete Git archive, a stall before the first header, and a stall during file content, including process and temporary-directory cleanup.

1. **Release hardening.** The current shallow-clone behavior is accepted for 0.1.0. Track enforceable transfer and temporary-disk budgets in [issue #6](https://github.com/orgobversary/xray/issues/6).
2. **Lockfile discovery.** Local engineering inspection recognizes six lockfile names as path evidence without reading their contents. Registry references link to the relevant tools' documentation; this does not validate the files.
3. **SPDX declarations.** Local inspection reports the root `project.license` string and Python SPDX comment tags as declarations. It does not validate expressions or determine applicable licenses. Other manifest fields and source-language comment syntaxes remain future work.
4. **SBOM discovery.** Local inspection recognizes selected SPDX 2.2/2.3 and CycloneDX 1.4–1.7 JSON markers within existing content limits. Discovery is not schema validation or proof of provenance. Other serializations and SPDX 3 are not supported. Specify SBOM generation separately.
5. **Provenance discovery.** Local inspection recognizes selected SLSA provenance v1 in-toto statement JSON markers within existing content limits. It does not verify schema, signatures, authenticity, or claims; other versions and envelopes are not recognized.
6. **Graph exports.** In a separate milestone, render imports, declared dependencies, and symbol containment from the report. Label each edge with the relationship observed. Test escaping and size limits before adding optional Graphviz rendering.
7. **Learning and comparison.** Build explain and comparison views on the registry and evidence schema in a separate milestone, then evaluate Markdown and research-data exports. No repository security score is planned.
