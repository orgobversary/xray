# XRAY roadmap

The published local-first 0.1.0 release preserves report schema 1. Remote archive reads have a single 30-second deadline. Offline tests cover a complete Git archive, a stall before the first header, and a stall during file content, including process and temporary-directory cleanup.

1. **Release hardening.** The current shallow-clone behavior is accepted for 0.1.0. Track enforceable transfer and temporary-disk budgets in [issue #6](https://github.com/orgobversary/xray/issues/6).
2. **Engineering evidence.** The 0.2.0 candidate introduces a bundled TOML registry and versioned local engineering findings. Extend registry entries with educational references.
3. **Detectors.** The first inspector recognizes packaging and quality declarations, workflow files, governance and maintenance files. Extend to SPDX identifiers, SBOM discovery, lockfiles, and provenance metadata. Specify release SBOM generation separately from discovery.
4. **Graph exports.** Render imports, declared dependencies, and symbol containment from the report. Label each edge with the relationship observed. Test escaping and size limits before adding optional Graphviz rendering.
5. **Learning and comparison.** Build explain and comparison views on the registry and evidence schema, then evaluate Markdown and research-data exports.
