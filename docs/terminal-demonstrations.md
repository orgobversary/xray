# Terminal demonstrations

These examples create a synthetic project in a new temporary directory and inspect its files as data. They require Python 3.11+ and an XRAY source checkout. Run the setup from the repository root; no inspected code is imported or executed.

```bash
xray_cli="$PWD/code_xray.py"
xray_demo=$(mktemp -d /tmp/xray-demo.XXXXXX)
mkdir -p "$xray_demo/src" "$xray_demo/tests"
printf 'import os\nfrom .storage import load\n' > "$xray_demo/src/main.py"
printf 'def load():\n    return "sample"\n' > "$xray_demo/src/storage.py"
printf 'def test_example():\n    assert True\n' > "$xray_demo/tests/test_sample.py"
printf '[project]\nname = "sample-project"\nversion = "1.0"\n\n[tool.ruff]\n' > "$xray_demo/pyproject.toml"
```

Each command below replaces the temporary absolute path in the displayed output with `<demo>`. This replacement only affects the terminal output; XRAY still inspects the temporary directory. The example has no personal data. Version numbers in your output may differ.

## Project map

```bash
python3 "$xray_cli" map "$xray_demo" | sed "s|$xray_demo|<demo>|g"
```

```text
Project map · <demo>

Entry candidate (1)
  src/main.py

Manifest (1)
  pyproject.toml

Source / configuration (1)
  src/storage.py

Tests (1)
  tests/test_sample.py

Groups are inferred from file and folder names.
```

Group names are filename and folder clues. They do not establish what a file does.

## Folder view

```bash
python3 "$xray_cli" map "$xray_demo" --view folders | sed "s|$xray_demo|<demo>|g"
```

```text
Project map · <demo>

Root files: 1
  src/ (2)
  tests/ (1)

Folder counts include inventoried files in subfolders.
```

## Python import view

```bash
python3 "$xray_cli" map "$xray_demo" --view imports | sed "s|$xray_demo|<demo>|g"
```

```text
Project map · <demo>

Python imports (2)
  src/main.py:1  imports os
  src/main.py:2  from .storage import load

Python AST declarations; imports are not resolved or confirmed to run.
```

The declarations are parsed from syntax. The view does not resolve `storage` to a file or establish that either import runs.

## Engineering inspection

```bash
python3 "$xray_cli" inspect "$xray_demo" | sed "s|$xray_demo|<demo>|g"
```

```text
Code X-Ray 0.3.0 · <demo>
Engineering findings: 2 (showing up to 20)
Packaging | Project metadata table | pyproject.toml [project]
Quality | Ruff configuration | pyproject.toml [tool.ruff]
Local declarations only. Hosted rules, successful runs, and publication require external evidence.
Results cover recognized rules in inspected files. Generated directories, credentials and symlinks are skipped. Lockfiles are recognized by name only; their contents are not read.
```

The findings identify local declarations. They do not prove hosted settings, successful checks, or publication. Warnings and omitted content can limit results on other projects. For the full inspection boundaries, see the [inspection guide](inspection-guide.md).

## Animated recordings

These GIFs show the same synthetic fixture. The recorded `xray` prompt is a helper around this checkout's Python CLI; it replaces the temporary path with `<demo>` and wraps long lines for the recording. See [regeneration instructions](demos/README.md) for the tapes, dependencies, and review procedure.

<details>
<summary>Project map</summary>

![Project map showing inferred groups and synthetic example paths.](assets/demos/map.gif)

</details>

<details>
<summary>Folder view</summary>

![Folder view showing synthetic file counts for the project root and two folders.](assets/demos/folders.gif)

</details>

<details>
<summary>Python imports</summary>

![Python import declarations with source paths and line numbers; imports are unresolved.](assets/demos/imports.gif)

</details>

<details>
<summary>Engineering inspection</summary>

![Engineering inspection showing two synthetic project declarations and their limitations.](assets/demos/inspect.gif)

</details>
