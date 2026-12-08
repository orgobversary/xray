# XRAY engineering invariants

- XRAY inspects targets as data. Do not import or execute inspected code, install inspected packages, run their scripts, or execute RPM scriptlets. Keep remote inspection non-interactive and preserve its documented limits and cleanup.
- Preserve existing CLI and report interfaces unless a maintainer explicitly approves a change. Keep inspection bounded and preserve secret exclusions, symlink handling, output-overwrite protection, and other security boundaries.
- Report observations with their evidence and limitations. Declarations, filenames, and syntactic clues do not prove execution, hosted protections, successful workflows, artifact provenance, or publication. Disclose omitted and untested material.
- Add regression tests for behavioral changes. Do not suppress failures or lower security and coverage gates to pass checks. Do not introduce dependencies without explaining the need and alternatives.
- Obtain maintainer authorization before commits, pushes, merges, tags, releases, repository settings changes, or paid infrastructure. Follow any narrower instructions provided for a milestone.
