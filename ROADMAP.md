# XRAY roadmap

The published local-first 0.1.0 release preserves report schema 1. Remote archive reads have a single 30-second deadline. Offline tests cover a complete Git archive, a stall before the first header, and a stall during file content, including process and temporary-directory cleanup.

1. **Release hardening.** The current shallow-clone behavior is accepted for 0.1.0. Evaluate enforceable transfer and temporary-disk budgets for future remote scanning.
2. **Engineering evidence.** Define a TOML registry linking tools to engineering responsibilities, detection rules, documentation, and limitations. Design a versioned finding with a domain, observation, evidence location, and detection method.
3. **Detectors.** Start with packaging, formatter and test configuration, CI workflows, and governance documents. Use a pinned Robinshood revision to compare findings with declarations. Extend to SPDX identifiers, SBOM files, lockfiles, and provenance metadata.
4. **Graph exports.** Render imports, declared dependencies, and symbol containment from the report. Label each edge with the relationship observed. Test escaping and size limits before adding optional Graphviz rendering.
5. **Learning and comparison.** Build explain and comparison views on the registry and evidence schema, then evaluate Markdown and research-data exports.
