<div align="center">
<pre>
                 =/;;/-                &#32;
                +:    //               &#32;
               /;      /;              &#32;
              -X        H.             &#32;
.//;;;:;;-,   X=        :+   .-;:=;:;#;.
M-       ,=;;;#:,      ,:#;;:=,       ,@
:#           :#.=/++++/=.$=           #=
 ,#;         #/:+/;,,/++:+/         ;+.&#32;
   ,+/.    ,;@+,        ,#H;,    ,/+,  &#32;
      ;+;;/= @.  .H##X   -X :///+;     &#32;
      ;+=;;;.@,  .XM@$.  =X.//;=#/.    &#32;
   ,;:      :@#=        =$H:     .+#-  &#32;
 ,#=         #;-///==///-//         =#,&#32;
;+           :#-;;;:;;;;-X-           +:
@-      .-;;;;M-        =M/;;;-.      -X
 :;;::;;-.    #-        :+    ,-;;-;:==&#32;
              ,X        H.             &#32;
               ;/      #=              &#32;
                //    +;               &#32;
                 '////'                &#32;

X R A Y
inspect first · never execute
</pre>
</div>

# Code X-Ray

A small, read-only Python CLI for getting oriented in unfamiliar code and RPM packages. No AI, API key, Python dependencies, server, or installation required. MIT licensed.

## Start here

Requires Python **3.11+**. From the checkout, try a synthetic example in a temporary directory.

```bash
demo=$(mktemp -d)
printf 'def greet():\n    return "hello"\n' > "$demo/example.py"
python3 code_xray.py scan "$demo" --section symbols
```

The symbols table identifies `greet` as a function at `example.py:1`. XRAY reads the declaration without calling the function.

For the installed command, create a virtual environment and install from this checkout.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install .
.venv/bin/code-xray --version
.venv/bin/code-xray scan "$demo" --json
```

Both commands accept directories and individual files. Quote paths containing spaces. Use `-o PATH` to create a new report outside the target directory. Existing report files are preserved. JSON contains the complete bounded report. `--section` and `--limit` control the terminal tables.

## GitHub / GitLab

With `git` installed, use the repository's HTTPS clone URL, not a file, tree, or branch page URL:

```bash
python3 code_xray.py scan https://github.com/celery/vine.git
python3 code_xray.py scan https://gitlab.com/group/project.git --json
```

The tool downloads a shallow, default-branch clone into a temporary directory, records its commit, materializes ordinary files using `git archive`, inspects them, then removes its temporary copy. There is no checkout, dependency installation, build, or execution of repository code. Git must have network access. Private repositories can use Git's existing credential helper; prompts are disabled and tokens embedded in URLs are rejected. Self-hosted HTTPS GitLab works the same way. For another branch, submodules, LFS content, or offline use, obtain your own local checkout and scan its path.

Remote limits bound inspected materialized content, not Git's network download or object database. An unusually large repository can still have a large clone. Links, oversized files, lockfiles, generated directories, and submodules are omitted from the remote inventory; warnings distinguish that from a full inventory.

## RPM packages

Requires the system `rpm` command. Query an RPM you downloaded, or query an installed package inside the current container/host:

```bash
python3 code_xray.py rpm ./some-package.rpm
python3 code_xray.py rpm python3 --installed
python3 code_xray.py rpm ./some-package.rpm --json -o package-report.json
```

Reports name/version/architecture/summary, requirements, provided capabilities, payload paths, and scriptlet **text**. It never installs the RPM or executes its scriptlets. It does not extract RPM payloads, download source RPMs, or determine whether a package is trustworthy. Inside a toolbox, `--installed` queries that toolbox's RPM database, not the Silverblue host's database. To inspect source contents, obtain/extract the source separately and run `scan` on that directory.

## Reading the output

| Section | Meaning | Evidence strength |
| --- | --- | --- |
| `files` | Inventory, language by extension, likely role | Role is a filename/path heuristic |
| `entries` | Python main guards and declared package entry points | Python AST or manifest declaration |
| `commands` | npm scripts | Declared text, never executed |
| `deps` | npm, PEP 621, Poetry, requirements, Cargo and Go dependencies | Manifest declarations, not installed versions |
| `imports` | Python imports and JS/TS import/require clues | AST for Python; text matches for JS/TS |
| `symbols` | Python functions, async functions, classes | Python AST |
| `calls` | Python call expressions | Syntactic targets; no claim they resolve or execute |
| `signals` | OpenAI, Ollama and selected HTTP request clues | Text matches with source locations; can match comments/docs |

Example: an `OpenAI reference` at `app/lib/agents.ts:75` means inspect that location. It does **not** establish that OpenAI powers every feature. A directory named `services` suggests processing; reading its functions establishes what it actually does.

Use the evidence to inspect a short range:

```bash
sed -n '60,100p' app/lib/agents.ts
```

Manifest line numbers are the first text match for a key and can be approximate when keys repeat. Python AST line numbers are exact for the scanned source. Relative file references resolve from the scanned root; a single-file scan uses its basename.

## Keep output focused

```bash
python3 code_xray.py scan . --section entries
python3 code_xray.py scan . --section imports --limit 40
python3 code_xray.py scan . --exclude data --exclude notebooks
python3 code_xray.py scan . --max-files 10000 --max-bytes 524288
```

Default limits: 5,000 inventoried files, 256 KiB per file, and 32 MiB of scanned content. Larger and binary files can appear in local inventories without content inspection. Read warnings and `summary.skipped_content`. Common generated folders, lockfiles, environment files, several common credential filenames and symlinks are excluded. `.gitignore` is not interpreted. **This is not a secret scrubber**: scripts, manifests, unusual credential files, dependencies and RPM scriptlets can contain private information. Review reports before sharing them. No report is uploaded by this tool.

No full execution tracing, dependency vulnerability lookup, dependency resolution, AST analysis for non-Python languages, complete route inference, or cross-file call graph is claimed. The scanner does not import scanned modules. It offers a compact, reproducible orientation map rather than an AI-written explanation.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

Tests use temporary fixtures and mock RPM queries; the script also works as an importable module (`scan(path)` returns a dictionary). JSON `schema_version` is `1`.

## Project materials

For local checks and release verification see [Contributing](CONTRIBUTING.md). Report handling and remote inspection limits are in [Security](SECURITY.md). Planned analysis features are in the [roadmap](ROADMAP.md).

## Project map

Run `code-xray map .` (or `python3 code_xray.py map .` from a checkout) for a compact view of likely file groups. Supply another local directory in place of `.`. Counts cover inventoried files and each group shows up to five paths in sorted order; `--limit 3` shows fewer examples. For example, `code-xray map . --limit 3 --exclude vendor --max-files 1000 --max-bytes 65536` adds a directory exclusion and changes the inspection limits.

Groups reuse the scan's filename and folder heuristics. They do not establish what code does or show relationships between components. The map uses the existing inventory exclusions and limits: generated directories, common credential names, lockfiles and symlinks are skipped; `.gitignore` is not interpreted. Oversized or otherwise unreadable content can still have an inventoried path; warnings identify incomplete inspection. This command reads files within the existing limits but never executes them. It is a terminal view, not a graph or a JSON report.

For more detail, use `code-xray map . --group tests` to list up to 20 sorted paths from one group, or add `--all` to list all inventoried paths in it. Available group names are shown in `code-xray map --help`. Use `code-xray map . --view folders` for an indented folder tree and recursive inventoried-file counts; root files are counted separately. This view shows up to 20 folders, or all inventoried folders with `--all`. Empty folders do not appear. The overview's `--limit` applies only to the overview; `--all` requires a group or detail view, and group and detail views cannot be combined. Counts and paths reflect the same exclusions and inspection limits.

Use `code-xray map . --view imports` for Python import declarations with source paths and lines, or add `--all` to show more than 20. XRAY parses Python syntax without importing or executing it. The view does not resolve modules to files or establish that an import runs; aliases are not shown. Other languages and dynamic imports are not included. Invalid Python and files omitted by the inspection boundaries can leave the view incomplete; check warnings. The overview's `--limit` cannot be combined with this view.

## Engineering inspection

Run `code-xray inspect .` for a local checkout overview or `code-xray inspect . --json` for the versioned engineering report. From a source checkout use `python code_xray.py inspect .`; the bundled `xray_registry` directory supplies the detection rules. Existing standalone `scan` and `rpm` commands still run from the single script.

Each finding identifies its domain, observation, relative evidence path, optional TOML key, method, and limitation. For example, a Ruff table is a parsed declaration, while a release workflow filename is path evidence. Hosted rules, actual workflow results, and published artifacts need independent verification. Review warnings and skipped-content counts when interpreting an empty result. Use `--exclude`, `--max-files`, and `--max-bytes` to control inspection.

Engineering inspection also recognizes `uv.lock`, `poetry.lock`, `Cargo.lock`, `package-lock.json`, `pnpm-lock.yaml`, and `yarn.lock` by filename in the root or nested directories. It never reads these files: a finding does not verify their format, freshness, installed packages, or integrity. Recognized lockfiles count toward the engineering inspection's file limit, including when they are empty, malformed, or oversized. Generated and explicitly excluded directories and symlinks remain excluded. Standalone `scan` continues to skip lockfiles entirely.

These are additional findings in the existing engineering JSON schema version 1; existing finding fields and types are unchanged. Engineering summary file counts and limit warnings can change when lockfiles are present. Educational references for the recognized formats are stored alongside their rules in `xray_registry/engineering.toml`; they are not fetched during inspection or included in the report.

Engineering inspection reports string-valued `project.license` in the root `pyproject.toml` and `# SPDX-License-Identifier: ...` comments in Python files. Python tokenization distinguishes comments from strings without executing source. Expressions are limited to 200 characters and a restricted ASCII character set; empty or unsupported values produce warnings. Invalid Python tokenization, oversized or excluded files, and unsupported comment syntaxes can leave findings incomplete. These declarations are not validated against SPDX identifiers and do not establish license applicability or legal status.

These are additive schema-version-1 engineering findings using the existing fields; their `method` can be `toml_value` or `source_comment`. Source-comment observations include the line number. The `scan` and `rpm` interfaces do not change. Registry references are static educational links and are not fetched during inspection.

Engineering inspection recognizes JSON documents with top-level SPDX 2.2 or 2.3 `spdxVersion` and `SPDXID: SPDXRef-DOCUMENT`, or CycloneDX 1.4 through 1.7 `bomFormat: CycloneDX` and `specVersion`. It checks structural markers, not full schemas: a match does not establish completeness, accuracy, origin, authenticity, or that a CycloneDX document is a software bill of materials. SPDX 3, XML, tag-value, RDF, and other versions and serializations are not recognized. Malformed or unsupported plausible candidates receive warnings; duplicate JSON keys and non-standard constants are rejected. Nested markers do not identify the containing document.

SBOM findings use the existing schema-version-1 fields with method `json_fields`; consumers that restrict method values should account for it. Inspection applies the existing per-file and total-byte limits and exclusions, and rejects JSON nested more than 64 levels, so SBOMs can be skipped; review `summary.skipped_content` and warnings. Files skipped by the byte limits cannot be identified as SBOMs. References are educational and are not fetched during inspection.

Engineering inspection also recognizes JSON objects with in-toto Statement v1 `_type`, SLSA provenance v1 `predicateType`, an array `subject`, and an object `predicate`. These are structural markers, not schema validation: signatures, authenticity, origin, subjects, and claims are not verified, and an unsigned statement does not establish an attestation. Other versions, DSSE envelopes, JSON Lines, and non-JSON formats are not recognized. Malformed or unsupported plausible candidates can produce warnings. The same JSON nesting, byte, file, and exclusion limits apply; skipped files cannot be identified. Findings are additive to engineering schema version 1 and use the existing `json_fields` method and finding fields; scan and RPM reports are unchanged. The registry reference is educational and is not fetched.
