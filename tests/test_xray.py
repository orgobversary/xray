import contextlib
import io
import json
import os
import re
import subprocess
import sys
import tarfile
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

import code_xray as x


class XrayTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def write(self, name, text):
        p = self.root / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
        return p

    def test_map_groups_counts_order_and_options(self):
        for name in (
            "tests/test_z.py",
            "tests/test_a.py",
            "tests/test_b.py",
            "docs/guide.md",
            "main.py",
        ):
            self.write(name, "x")
        self.write("hidden/test_skip.py", "x")
        (self.root / "tests" / "test_link.py").symlink_to(self.root / "main.py")
        output = x.project_map(self.root, 5000, 100, ["hidden"], 2)
        self.assertIn(
            "Tests (3)\n  tests/test_a.py\n  tests/test_b.py\n  +1 more", output
        )
        self.assertIn("Documentation (1)\n  docs/guide.md", output)
        self.assertIn("Entry candidate (1)\n  main.py", output)
        self.assertNotIn("test_skip", output)
        self.assertNotIn("test_link", output)
        self.assertEqual(output, x.project_map(self.root, 5000, 100, ["hidden"], 2))
        self.assertTrue(
            output.endswith("Groups are inferred from file and folder names.")
        )
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream):
            self.assertEqual(
                x.main(
                    [
                        "map",
                        str(self.root),
                        "--limit",
                        "1",
                        "--exclude",
                        "hidden",
                        "--max-files",
                        "2",
                        "--max-bytes",
                        "1",
                    ]
                ),
                0,
            )
        self.assertIn("File limit reached (2)", stream.getvalue())
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            x.main(["map", str(self.root), "--limit", "6"])

    def test_map_empty_size_and_terminal_controls(self):
        self.assertIn("No files found.", x.project_map(self.root, 100, 10, [], 5))
        self.write("test_\x1b[31m.py", "0123456789")
        output = x.project_map(self.root, 100, 2, [], 5)
        self.assertIn("Tests (1)", output)
        self.assertIn("oversize", output)
        self.assertNotIn("\x1b", output)
        with self.assertRaises(ValueError):
            x.project_map(self.root / "missing", 100, 2, [], 5)

    def test_map_group_detail_and_all(self):
        for i in reversed(range(25)):
            self.write(f"tests/test_{i:02}.py", "x")
        self.write("excluded/test_no.py", "x")
        (self.root / "tests" / "test_link.py").symlink_to(
            self.root / "tests/test_00.py"
        )
        output = x.project_map(self.root, 5000, 100, ["excluded"], 5, "tests")
        self.assertIn("Tests (25)", output)
        self.assertLess(output.index("test_00.py"), output.index("test_19.py"))
        self.assertNotIn("test_20.py", output)
        self.assertIn("+5 more (use --all)", output)
        self.assertNotIn("test_link", output)
        expanded = x.project_map(self.root, 5000, 100, ["excluded"], 5, "tests", True)
        self.assertIn("test_24.py", expanded)
        self.assertNotIn("+5 more", expanded)
        self.assertIn(
            "No files in this group.",
            x.project_map(self.root, 5000, 100, [], 5, "storage"),
        )
        self.assertIn(
            "File limit reached", x.project_map(self.root, 1, 100, [], 5, "tests")
        )

    def test_map_group_cli_validation(self):
        self.write("tests/test_a.py", "long")
        self.write("tests/test_\x1b[31m.py", "x")
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertEqual(
                x.main(
                    [
                        "map",
                        str(self.root),
                        "--group",
                        "tests",
                        "--all",
                        "--max-bytes",
                        "1",
                    ]
                ),
                0,
            )
        self.assertIn("tests/test_a.py", output.getvalue())
        self.assertIn("oversize", output.getvalue())
        self.assertNotIn("\x1b", output.getvalue())
        for flags in (
            ["--all"],
            ["--group", "tests", "--limit", "2"],
            ["--group", "unknown"],
        ):
            with (
                contextlib.redirect_stderr(io.StringIO()),
                self.assertRaises(SystemExit),
            ):
                x.main(["map", str(self.root), *flags])

    def test_map_folder_view_counts_exclusions_and_empty(self):
        empty = x.project_map(self.root, 5000, 100, [], 5, view="folders")
        self.assertIn("Root files: 0\nNo inventoried folders.", empty)
        self.write("root.py", "x")
        self.write("a/one.py", "x")
        self.write("a/sub/two.py", "large")
        self.write("b/three.py", "x")
        self.write("excluded/no.py", "x")
        (self.root / "link").symlink_to(self.root / "a", target_is_directory=True)
        output = x.project_map(self.root, 5000, 2, ["excluded"], 5, view="folders")
        self.assertIn("Root files: 1\n  a/ (2)\n    sub/ (1)\n  b/ (1)", output)
        self.assertNotIn("excluded/", output)
        self.assertNotIn("link/", output)
        self.assertIn("oversize", output)
        self.assertTrue(
            output.endswith("Folder counts include inventoried files in subfolders.")
        )
        self.assertEqual(
            output, x.project_map(self.root, 5000, 2, ["excluded"], 5, view="folders")
        )
        self.assertIn(
            "File limit reached",
            x.project_map(self.root, 1, 100, [], 5, view="folders"),
        )

    def test_map_folder_view_truncation_and_cli(self):
        for i in reversed(range(25)):
            self.write(f"dir_{i:02}/file.py", "x")
        self.write("dir_\x1b[31m/file.py", "x")
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertEqual(x.main(["map", str(self.root), "--view", "folders"]), 0)
        self.assertIn("+6 more folders (use --all)", output.getvalue())
        expanded = io.StringIO()
        with contextlib.redirect_stdout(expanded):
            self.assertEqual(
                x.main(["map", str(self.root), "--view", "folders", "--all"]), 0
            )
        self.assertIn("dir_24/ (1)", expanded.getvalue())
        self.assertNotIn("\x1b", expanded.getvalue())
        self.assertNotIn("more folders", expanded.getvalue())
        for flags in (
            ["--view", "folders", "--group", "tests"],
            ["--view", "folders", "--limit", "2"],
            ["--view", "unknown"],
        ):
            with (
                contextlib.redirect_stderr(io.StringIO()),
                self.assertRaises(SystemExit),
            ):
                x.main(["map", str(self.root), *flags])

    def test_map_python_imports_evidence_and_bounds(self):
        self.write(
            "app.py",
            "import os\nfrom .models import Thing, Other\nfrom . import utils\n",
        )
        self.write("bad.py", "import broken\nif (\n")
        self.write("large.py", "import hidden\n" + "#" * 1000)
        self.write("ignored/secret.py", "import excluded\n")
        self.write("other.js", 'import "not_python";')
        self.write("evil\x1b[31m.py", "import sys\n")
        (self.root / "link.py").symlink_to(self.root / "app.py")
        result = x.project_map(self.root, 5000, 200, ["ignored"], 5, view="imports")
        self.assertIn("Python imports (4)", result)
        self.assertIn("app.py:1  imports os", result)
        self.assertIn("app.py:2  from .models import Thing, Other", result)
        self.assertIn("app.py:3  from . import utils", result)
        self.assertIn("bad.py: Python parsing failed", result)
        self.assertIn("oversize", result)
        self.assertNotIn("not_python", result)
        self.assertNotIn("ignored/", result)
        self.assertNotIn("link.py", result)
        self.assertNotIn("\x1b", result)
        self.assertIn("not resolved or confirmed to run", result)
        self.assertEqual(
            result, x.project_map(self.root, 5000, 200, ["ignored"], 5, view="imports")
        )
        self.assertIn(
            "File limit reached",
            x.project_map(self.root, 1, 200, [], 5, view="imports"),
        )

    def test_map_python_imports_empty_truncation_and_cli(self):
        self.assertIn(
            "No Python imports found.",
            x.project_map(self.root, 100, 5000, [], 5, view="imports"),
        )
        self.write("many.py", "".join(f"import module_{i:02}\n" for i in range(25)))
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertEqual(x.main(["map", str(self.root), "--view", "imports"]), 0)
        self.assertIn("Python imports (25)", output.getvalue())
        self.assertIn("many.py:20  imports module_19", output.getvalue())
        self.assertNotIn("module_20", output.getvalue())
        self.assertIn("+5 more (use --all)", output.getvalue())
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertEqual(
                x.main(["map", str(self.root), "--view", "imports", "--all"]), 0
            )
        self.assertIn("many.py:25  imports module_24", output.getvalue())
        for flags in (
            ["--view", "imports", "--group", "tests"],
            ["--view", "imports", "--limit", "2"],
        ):
            with (
                contextlib.redirect_stderr(io.StringIO()),
                self.assertRaises(SystemExit),
            ):
                x.main(["map", str(self.root), *flags])

    def test_provenance_markers_and_limits(self):
        statement = {
            "_type": "https://in-toto.io/Statement/v1",
            "predicateType": "https://slsa.dev/provenance/v1",
            "subject": [],
            "predicate": {},
        }
        valid = json.dumps(statement)
        self.write("valid.json", valid)
        self.write("nested.json", json.dumps({"nested": statement}))
        self.write(
            "unsupported.json",
            json.dumps(
                {**statement, "predicateType": "https://slsa.dev/provenance/v2"}
            ),
        )
        self.write("bad.json", valid[:-1])
        self.write("duplicate.json", valid[:-1] + ', "predicate": {}}')
        self.write("incomplete.json", json.dumps({**statement, "subject": {}}))
        self.write("large.json", valid[:-1] + ', "padding": "' + "x" * 1000 + '"}')
        self.write("excluded/valid.json", valid)
        (self.root / "link.json").symlink_to(self.root / "valid.json")
        report = x.engineering_report(self.root, 5000, 500, ["excluded"])
        rows = [r for r in report["findings"] if "SLSA provenance" in r["observation"]]
        self.assertEqual([r["path"] for r in rows], ["valid.json"])
        self.assertEqual(rows[0]["method"], "json_fields")
        self.assertIn("not verified", rows[0]["limitation"])
        self.assertEqual(
            set(rows[0]),
            {"domain", "observation", "path", "key", "method", "limitation"},
        )
        for name in (
            "unsupported.json",
            "bad.json",
            "duplicate.json",
            "incomplete.json",
        ):
            self.assertTrue(
                any(name in w and "provenance" in w for w in report["warnings"])
            )
        self.assertEqual(report["summary"]["skipped_content"]["oversize"], 1)
        self.assertEqual(report["schema_version"], 1)
        self.assertEqual(x.provenance_document(valid), (True, False))
        self.assertEqual(x.provenance_document("[]"), (False, False))
        self.assertEqual(
            x.provenance_document(
                valid[:-1] + ', "deep": ' + "[" * 65 + "0" + "]" * 65 + "}"
            ),
            (False, True),
        )

    def test_python_ast_and_no_execution(self):
        self.write(
            "main.py",
            'import os\nfrom .data import read\ndef main():\n    return read()\nif __name__ == "__main__":\n    raise RuntimeError("never execute")\n',
        )
        r = x.scan(self.root)
        self.assertEqual(r["symbols"][0]["name"], "main")
        self.assertEqual(r["imports"][1]["module"], ".data")
        self.assertEqual(r["entry_points"][0]["line"], 5)
        self.assertIn("read", [c["target"] for c in r["calls"]])

    def test_engineering_declarations(self):
        self.write(".github/workflows/ci.yml", "malformed YAML is still a file")
        self.write(
            "pyproject.toml", '[project.scripts]\nhello="demo:run"\n[tool.ruff]\n'
        )

        def inspect():
            return x.engineering_report(self.root, 5000, 262144, [])

        result = inspect()
        self.assertEqual(result, inspect())
        self.assertEqual((result["kind"], result["schema_version"]), ("engineering", 1))
        rows = result["findings"]
        self.assertEqual(
            {r["key"] for r in rows}, {None, "project", "project.scripts", "tool.ruff"}
        )
        self.assertTrue(any("hello = demo:run" in r["observation"] for r in rows))
        workflow = next(r for r in rows if r["method"] == "path")
        self.assertEqual(workflow["path"], ".github/workflows/ci.yml")
        self.assertIn("Filename", workflow["limitation"])
        self.assertIn("tool.ruff", x.render(result, "overview", 20))

    def test_engineering_incomplete_and_excluded(self):
        self.write("pyproject.toml", "[broken")
        self.write(".github/workflows/ci.yml", "")
        (self.root / "SECURITY.md").symlink_to(self.root / "pyproject.toml")
        result = x.engineering_report(self.root, 5000, 262144, [".github"])
        self.assertEqual(result["findings"], [])
        self.assertTrue(any("malformed TOML" in w for w in result["warnings"]))
        self.assertEqual(
            x.engineering_report(self.root, 100, 2, [])["summary"]["skipped_content"][
                "oversize"
            ],
            1,
        )
        self.assertTrue(
            any(
                "incomplete" in w
                for w in x.engineering_report(self.root, 1, 262144, [])["warnings"]
            )
        )

    def test_engineering_lockfile_paths_without_reading_contents(self):
        names = (
            "uv.lock",
            "poetry.lock",
            "Cargo.lock",
            "package-lock.json",
            "pnpm-lock.yaml",
            "yarn.lock",
        )
        for index, name in enumerate(names):
            content = "version = 1\n" if name == "uv.lock" else "malformed!" * 50
            self.write(f"projects/{index}/{name}", content)
        self.write("projects/other/UV.lock", "not recognized")
        self.write("projects/other/package-lock.json.bak", "not recognized")
        original_open = Path.open

        def guarded_open(path, *args, **kwargs):
            if path.name in x.LOCKS:
                raise AssertionError("lockfile contents must not be opened")
            return original_open(path, *args, **kwargs)

        with patch.object(Path, "open", guarded_open):
            result = x.engineering_report(self.root, 5000, 1, [])
        rows = [row for row in result["findings"] if row["domain"] == "Supply chain"]
        self.assertEqual({Path(row["path"]).name for row in rows}, set(names))
        self.assertEqual(len(rows), len(names))
        for row in rows:
            self.assertEqual(
                set(row),
                {"domain", "observation", "path", "key", "method", "limitation"},
            )
            self.assertEqual((row["key"], row["method"]), (None, "path"))
            self.assertIn("not verified", row["limitation"])
        self.assertEqual(result["summary"]["content_bytes_read"], 0)
        self.assertFalse(
            any(Path(row["path"]).name in x.LOCKS for row in x.scan(self.root)["files"])
        )

    def test_engineering_lockfile_exclusions_and_bounds(self):
        self.write("a/uv.lock", "")
        self.write("b/poetry.lock", "")
        self.write("excluded/Cargo.lock", "")
        self.write("node_modules/package-lock.json", "")
        (self.root / "yarn.lock").symlink_to(self.root / "a/uv.lock")
        result = x.engineering_report(self.root, 5000, 100, ["excluded"])
        self.assertEqual(
            [r["path"] for r in result["findings"]], ["a/uv.lock", "b/poetry.lock"]
        )
        limited = x.engineering_report(self.root, 1, 100, ["excluded"])
        self.assertEqual([r["path"] for r in limited["findings"]], ["a/uv.lock"])
        self.assertTrue(any("File limit" in warning for warning in limited["warnings"]))

    def test_inspect_cli_output(self):
        self.write("pyproject.toml", "# tool.ruff is only a comment")
        output = self.root / "output.json"
        args = ["inspect", str(self.root), "--json", "-o", str(output)]
        self.assertEqual(x.main(args), 0)
        original = output.read_bytes()
        self.assertEqual(json.loads(original)["findings"], [])
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(x.main(args), 1)
            self.assertEqual(x.main(["inspect", "https://example.org/project"]), 1)
        self.assertEqual(output.read_bytes(), original)

    def test_engineering_spdx_declarations_and_comment_tokens(self):
        self.write("pyproject.toml", '[project]\nlicense = "MIT OR Apache-2.0"\n')
        self.write(
            "pkg/example.py",
            "# SPDX-License-Identifier: (MIT OR Apache-2.0)\n"
            'x = "# SPDX-License-Identifier: Fake"\n'
            's = """\n# SPDX-License-Identifier: Fake-2\n"""\n'
            'raise RuntimeError("never run")\n',
        )
        result = x.engineering_report(self.root, 5000, 262144, [])
        rows = [row for row in result["findings"] if row["domain"] == "Licensing"]
        self.assertEqual(len(rows), 2)
        source = next(row for row in rows if row["method"] == "source_comment")
        self.assertEqual(source["path"], "pkg/example.py")
        self.assertEqual(source["key"], "SPDX-License-Identifier")
        self.assertIn("(MIT OR Apache-2.0) (line 1)", source["observation"])
        manifest = next(row for row in rows if row["method"] == "toml_value")
        self.assertEqual(manifest["key"], "project.license")
        self.assertIn("MIT OR Apache-2.0", manifest["observation"])
        for row in rows:
            self.assertEqual(
                set(row),
                {"domain", "observation", "path", "key", "method", "limitation"},
            )
            self.assertIn("not verified", row["limitation"])
        self.assertEqual(result["schema_version"], 1)

    def test_engineering_lockfile_and_spdx_evidence_coexist(self):
        self.write("nested/uv.lock", "contents are not inspected")
        self.write("main.py", "# SPDX-License-Identifier: MIT\n")
        self.write("pyproject.toml", '[project]\nlicense = "Apache-2.0"\n')
        report = x.engineering_report(self.root, 100, 4096, [])
        evidence = {(row["path"], row["method"]) for row in report["findings"]}
        self.assertTrue(
            {
                ("nested/uv.lock", "path"),
                ("main.py", "source_comment"),
                ("pyproject.toml", "toml_value"),
            }
            <= evidence
        )

    def test_engineering_spdx_invalid_excluded_and_oversized(self):
        self.write("pyproject.toml", '[project]\nlicense = ""\n')
        self.write(
            "a.py", "# SPDX-License-Identifier: \n# SPDX-License-Identifier: MIT;bad\n"
        )
        self.write("b.py", "# SPDX-License-Identifier: " + "a" * 201 + "\n")
        self.write("large.py", "# SPDX-License-Identifier: MIT\n" + "#" * 200)
        self.write("excluded/secret.py", "# SPDX-License-Identifier: MIT\n")
        (self.root / "alias.py").symlink_to(self.root / "a.py")
        result = x.engineering_report(self.root, 5000, 100, ["excluded"])
        self.assertFalse(
            any(row["domain"] == "Licensing" for row in result["findings"])
        )
        self.assertTrue(any("project.license" in w for w in result["warnings"]))
        self.assertTrue(any("a.py:1" in w for w in result["warnings"]))
        self.assertTrue(any("a.py:2" in w for w in result["warnings"]))
        self.assertGreaterEqual(result["summary"]["skipped_content"]["oversize"], 2)

    def test_engineering_spdx_malformed_sources_are_incomplete(self):
        self.write("pyproject.toml", "[broken")
        self.write("bad.py", '# SPDX-License-Identifier: MIT\ns = """unterminated')
        result = x.engineering_report(self.root, 5000, 262144, [])
        self.assertFalse(
            any(row["domain"] == "Licensing" for row in result["findings"])
        )
        self.assertTrue(any("malformed TOML" in w for w in result["warnings"]))
        self.assertTrue(any("tokenization failed" in w for w in result["warnings"]))

    def test_engineering_spdx_value_length_is_bounded(self):
        self.write("pyproject.toml", '[project]\nlicense = "' + "x" * 201 + '"\n')
        self.write("long.py", "# SPDX-License-Identifier: " + "x" * 201 + "\n")
        result = x.engineering_report(self.root, 100, 4096, [])
        self.assertFalse(
            any(row["domain"] == "Licensing" for row in result["findings"])
        )
        self.assertTrue(any("long.py:1" in warning for warning in result["warnings"]))
        self.assertTrue(
            any("project.license" in warning for warning in result["warnings"])
        )

    def test_sbom_json_supported_versions_and_evidence(self):
        examples = {
            **{
                f"spdx-{v}.json": {
                    "spdxVersion": f"SPDX-{v}",
                    "SPDXID": "SPDXRef-DOCUMENT",
                }
                for v in ("2.2", "2.3")
            },
            **{
                f"nested/cdx-{v}.json": {"bomFormat": "CycloneDX", "specVersion": v}
                for v in ("1.4", "1.5", "1.6", "1.7")
            },
        }
        for name, content in examples.items():
            self.write(name, json.dumps(content))
        self.write("uv.lock", "not read")
        self.write("example.py", "# SPDX-License-Identifier: MIT\n")
        result = x.engineering_report(self.root, 100, 4096, [])
        self.assertEqual(result, x.engineering_report(self.root, 100, 4096, []))
        findings = [r for r in result["findings"] if r["method"] == "json_fields"]
        self.assertEqual({r["path"] for r in findings}, set(examples))
        for row in findings:
            self.assertEqual(
                set(row),
                {"domain", "observation", "path", "key", "method", "limitation"},
            )
            self.assertIn("not verified", row["limitation"])
            self.assertIn("structural", row["limitation"].lower())
        self.assertTrue(any(r["method"] == "path" for r in result["findings"]))
        self.assertTrue(
            any(r["method"] == "source_comment" for r in result["findings"])
        )
        self.assertEqual(result["schema_version"], 1)

    def test_sbom_json_negative_malformed_and_bounds(self):
        self.write("ordinary.json", '{"hello": "world"}')
        self.write("array.json", '[{"bomFormat":"CycloneDX","specVersion":"1.7"}]')
        self.write(
            "embedded.json",
            '{"nested":{"spdxVersion":"SPDX-2.3","SPDXID":"SPDXRef-DOCUMENT"}}',
        )
        self.write("bad.json", '{"bomFormat":"CycloneDX",')
        self.write(
            "duplicate.json",
            '{"bomFormat":"CycloneDX","bomFormat":"CycloneDX","specVersion":"1.7"}',
        )
        self.write(
            "nested-duplicate.json",
            '{"bomFormat":"CycloneDX","specVersion":"1.7","x":{"a":1,"a":2}}',
        )
        self.write(
            "constant.json", '{"bomFormat":"CycloneDX","specVersion":"1.7","x":NaN}'
        )
        self.write(
            "deep.json",
            '{"bomFormat":"CycloneDX","specVersion":"1.7","x":'
            + "[" * 1200
            + "0"
            + "]" * 1200
            + "}",
        )
        self.write(
            "unsupported.json", '{"spdxVersion":"SPDX-3.0","SPDXID":"SPDXRef-DOCUMENT"}'
        )
        self.write("incomplete.json", '{"spdxVersion":"SPDX-2.3","SPDXID":"wrong"}')
        self.write(
            "oversize.json",
            '{"bomFormat":"CycloneDX","specVersion":"1.7","x":"' + "a" * 5000 + '"}',
        )
        self.write("excluded/bom.json", '{"bomFormat":"CycloneDX","specVersion":"1.7"}')
        self.write(
            "node_modules/bom.json", '{"bomFormat":"CycloneDX","specVersion":"1.7"}'
        )
        self.write("credentials.json", '{"bomFormat":"CycloneDX","specVersion":"1.7"}')
        (self.root / "link.json").symlink_to(self.root / "excluded/bom.json")
        result = x.engineering_report(self.root, 100, 4096, ["excluded"])
        self.assertFalse(any(r["method"] == "json_fields" for r in result["findings"]))
        for name in (
            "bad.json",
            "duplicate.json",
            "nested-duplicate.json",
            "constant.json",
            "deep.json",
            "unsupported.json",
            "incomplete.json",
        ):
            self.assertTrue(any(name in w for w in result["warnings"]), name)
        self.assertFalse(any("ordinary.json" in w for w in result["warnings"]))
        self.assertEqual(result["summary"]["skipped_content"]["oversize"], 1)

    def test_sbom_depth_boundary_and_string_escapes(self):
        prefix = '{"bomFormat":"CycloneDX","specVersion":"1.7","x":'
        valid = prefix + "[" * 63 + json.dumps('"[[{\\') + "]" * 63 + "}"
        too_deep = prefix + "[" * 64 + "0" + "]" * 64 + "}"
        self.write("valid.json", valid)
        self.write("too-deep.json", too_deep)
        result = x.engineering_report(self.root, 100, 4096, [])
        self.assertEqual(
            [r["path"] for r in result["findings"] if r["method"] == "json_fields"],
            ["valid.json"],
        )
        self.assertTrue(any("too-deep.json" in w for w in result["warnings"]))

    def test_manifest_evidence(self):
        self.write(
            "package.json",
            json.dumps(
                {
                    "scripts": {"dev": "vite"},
                    "dependencies": {"react": "^19"},
                    "bin": "cli.js",
                }
            ),
        )
        self.write(
            "pyproject.toml",
            '[project]\ndependencies=["pandas>=2"]\n[project.scripts]\nxray="pkg.cli:main"\n',
        )
        r = x.scan(self.root)
        self.assertEqual(len(r["dependencies"]), 2)
        self.assertEqual(r["commands"][0]["command"], "vite")
        self.assertTrue(any("pkg.cli:main" in e["value"] for e in r["entry_points"]))

    def test_exclusions_and_links(self):
        self.write(".env.local", "OPENAI_API_KEY=secret")
        self.write("node_modules/x.js", 'fetch("x")')
        self.write("data/private.py", "secret=1")
        self.write("real.py", "x=1")
        (self.root / "alias.py").symlink_to(self.root / "real.py")
        r = x.scan(self.root, exclude=["data"])
        self.assertEqual([f["path"] for f in r["files"]], ["real.py"])
        self.assertFalse(r["signals"])

    def test_bounds_and_bad_source(self):
        self.write("a.py", "def broken(")
        self.write("b.py", "x" * 300)
        r = x.scan(self.root, max_bytes=100)
        self.assertTrue(any("parsing failed" in w for w in r["warnings"]))
        self.assertEqual(r["summary"]["skipped_content"]["oversize"], 1)
        r = x.scan(self.root, max_files=1)
        self.assertEqual(len(r["files"]), 1)
        self.assertTrue(any("File limit" in w for w in r["warnings"]))

    def test_js_clues_and_signals(self):
        self.write(
            "app/transport.ts",
            'import {x} from "openai";\nfetch("https://api.openai.com/v1/agents/sessions");\n',
        )
        r = x.scan(self.root)
        self.assertEqual(r["imports"][0]["module"], "openai")
        self.assertEqual(r["signals"][0]["line"], 2)
        self.assertNotIn("https://", json.dumps(r["signals"]))

    def test_json_output_and_refuse_overwrite(self):
        self.write("main.py", "pass")
        output = self.root / "report.json"
        self.assertEqual(
            x.main(["scan", str(self.root), "--json", "-o", str(output)]), 0
        )
        self.assertEqual(json.loads(output.read_text())["schema_version"], 1)
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(x.main(["scan", str(self.root), "-o", str(output)]), 1)

    def test_remote_credentials_rejected_before_git(self):
        with self.assertRaises(ValueError):
            x.remote_scan("https://token@example.com/repo.git", None)

    @unittest.skipUnless(x.shutil.which("git"), "git unavailable")
    def test_remote_snapshot_with_local_git_fixture(self):
        self.write("main.py", "def hello():\n    return 42\n")
        self.write(".env", "secret=hidden")
        (self.root / "link.py").symlink_to("main.py")
        x.run(["git", "init", str(self.root)])
        x.run(["git", "-C", str(self.root), "add", "."])
        x.run(
            [
                "git",
                "-C",
                str(self.root),
                "-c",
                "user.name=Test",
                "-c",
                "user.email=test@example.invalid",
                "commit",
                "-m",
                "fixture",
            ]
        )
        original = x.run

        def local_clone(argv, **kwargs):
            if "clone" in argv:
                argv = [
                    "protocol.file.allow=always"
                    if a == "protocol.file.allow=never"
                    else a
                    for a in argv
                ]
                argv[-2] = str(self.root)
            return original(argv, **kwargs)

        stdout = io.StringIO()
        with (
            patch.object(x, "run", side_effect=local_clone),
            contextlib.redirect_stdout(stdout),
        ):
            status = x.main(["scan", "https://example.invalid/repo.git", "--json"])
        self.assertEqual(status, 0)
        r = json.loads(stdout.getvalue())
        self.assertEqual(len(r["commit"]), 40)
        self.assertEqual([f["path"] for f in r["files"]], ["main.py"])
        self.assertEqual(r["symbols"][0]["name"], "hello")

    def assert_archive_stall(self, prefix):
        # Use a real pipe and a finite producer lifetime to bound a failing test.
        payload = self.root / "prefix.tar"
        payload.write_bytes(prefix)
        marker = self.root / "ready"
        producer = (
            "import pathlib, sys, time\n"
            "sys.stdout.buffer.write(pathlib.Path(sys.argv[1]).read_bytes())\n"
            "sys.stdout.buffer.flush()\n"
            "pathlib.Path(sys.argv[2]).touch()\n"
            "time.sleep(8)\n"
        )
        spawn = subprocess.Popen
        children = []
        workdirs = []

        def archive(argv, **kwargs):
            self.assertIn("archive", argv)
            workdirs.append(Path(argv[argv.index("-C") + 1]).parent)
            self.assertTrue(workdirs[-1].is_dir())
            child = spawn(
                [sys.executable, "-c", producer, str(payload), str(marker)], **kwargs
            )
            children.append(child)
            return child

        stderr = io.StringIO()
        output = self.root / "report.json"
        start = time.monotonic()
        with (
            patch.object(x, "ARCHIVE_TIMEOUT_SECONDS", 1),
            patch.object(x.shutil, "which", return_value="git"),
            patch.object(x, "run", side_effect=["", "fixture"]),
            patch.object(x.subprocess, "Popen", side_effect=archive),
            contextlib.redirect_stderr(stderr),
        ):
            status = x.main(
                ["scan", "https://example.invalid/repo.git", "-o", str(output)]
            )
        self.assertLess(time.monotonic() - start, 5)
        self.assertTrue(marker.exists())
        self.assertEqual(status, 1)
        self.assertIn("git archive timed out", stderr.getvalue())
        self.assertFalse(output.exists())
        (child,) = children
        self.assertIsNotNone(child.returncode)
        if os.name == "posix":
            with self.assertRaises(ChildProcessError):
                os.waitpid(child.pid, os.WNOHANG)
        self.assertFalse(workdirs[0].exists())

    def test_archive_stalls_before_first_header(self):
        self.assert_archive_stall(b"")

    def test_archive_stalls_mid_file(self):
        member = tarfile.TarInfo("partial.py")
        member.size = 64 * 1024
        self.assert_archive_stall(member.tobuf() + b"x" * (16 * 1024))

    def test_rpm_queries_no_install(self):
        responses = [
            "demo\n1-1\nx86_64\nExample\n",
            "python3\n",
            "demo = 1\n",
            "/usr/bin/demo\n",
            "postinstall scriptlet: echo example\n",
        ]
        with (
            patch.object(x.shutil, "which", return_value="/usr/bin/rpm"),
            patch.object(x, "run", side_effect=responses) as run,
        ):
            r = x.rpm_report("demo", installed=True)
            self.assertEqual(r["metadata"]["name"], "demo")
            for call in run.call_args_list:
                self.assertEqual(call.args[0][:2], ["rpm", "-q"])
                self.assertNotIn("-i", call.args[0])

    def test_color_detection_and_overrides(self):
        class Terminal(io.StringIO):
            def isatty(self):
                return True

        tty = Terminal()
        redirected = io.StringIO()
        with patch.dict(os.environ, {"TERM": "xterm-256color"}, clear=True):
            self.assertTrue(x.color_enabled("auto", tty))
            self.assertFalse(x.color_enabled("auto", redirected))
            self.assertTrue(x.color_enabled("always", redirected))
            self.assertFalse(x.color_enabled("never", tty))
        with patch.dict(os.environ, {"TERM": "dumb"}, clear=True):
            self.assertFalse(x.color_enabled("auto", tty))
            self.assertTrue(x.color_enabled("always", tty))
        with patch.dict(os.environ, {"TERM": "xterm", "NO_COLOR": "1"}, clear=True):
            self.assertFalse(x.color_enabled("auto", tty))
            self.assertTrue(x.color_enabled("always", tty))
        with patch.dict(os.environ, {}, clear=True):
            self.assertFalse(x.color_enabled("auto", tty))

    def test_color_auto_cli_and_no_color_environment(self):
        class Terminal(io.StringIO):
            def isatty(self):
                return True

        self.write("main.py", "import os\n")
        for env, expected in (
            ({"TERM": "xterm"}, True),
            ({"TERM": "dumb"}, False),
            ({"TERM": "xterm", "NO_COLOR": "1"}, False),
        ):
            with patch.dict(os.environ, env, clear=True):
                out = Terminal()
                with contextlib.redirect_stdout(out):
                    self.assertEqual(
                        x.main(["map", str(self.root), "--color", "auto"]), 0
                    )
                self.assertEqual("\x1b[" in out.getvalue(), expected)
                redirected = io.StringIO()
                with contextlib.redirect_stdout(redirected):
                    self.assertEqual(x.main(["map", str(self.root)]), 0)
                self.assertNotIn("\x1b", redirected.getvalue())
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            x.main(["map", str(self.root), "--color", "invalid"])

    def test_color_modes_match_plain_and_highlight_imports(self):
        self.write("app.py", "import os\nfrom .models import Thing, Other\n")
        self.write("evil\x1b[31m.py", "import sys\n")
        ansi = re.compile(r"\x1b\[[0-9;]*m")

        def output(args):
            stream = io.StringIO()
            with contextlib.redirect_stdout(stream):
                self.assertEqual(x.main(args), 0)
            return stream.getvalue()

        for args in (
            ["map", str(self.root)],
            ["map", str(self.root), "--view", "imports"],
            ["map", str(self.root), "--view", "folders"],
            ["scan", str(self.root), "--section", "imports"],
            ["inspect", str(self.root)],
        ):
            plain = output([*args, "--color", "never"])
            colored = output([*args, "--color", "always"])
            self.assertIn("\x1b[", colored)
            stripped = ansi.sub("", colored)
            self.assertEqual(plain, stripped)
            self.assertNotIn("\x1b", stripped)
        imports = output(
            ["map", str(self.root), "--view", "imports", "--color", "always"]
        )
        self.assertIn("\x1b[36mfrom\x1b[0m", imports)
        self.assertIn("\x1b[32m.models\x1b[0m", imports)
        self.assertIn("\x1b[32mThing, Other\x1b[0m", imports)
        self.assertIn("\x1b[90m2\x1b[0m", imports)

    def test_color_argument_errors_preserve_status_and_honor_stderr(self):
        for flag in (["--color", "always"], ["--color=always"]):
            err = io.StringIO()
            with (
                contextlib.redirect_stderr(err),
                self.assertRaises(SystemExit) as result,
            ):
                x.main(["map", str(self.root), "--all", *flag])
            self.assertEqual(result.exception.code, 2)
            self.assertIn("\x1b[31m", err.getvalue())
            self.assertIn("--all requires --group or --view", err.getvalue())
        err = io.StringIO()
        with contextlib.redirect_stderr(err), self.assertRaises(SystemExit) as result:
            x.main(["map", str(self.root), "--all", "--color", "never"])
        self.assertEqual(result.exception.code, 2)
        self.assertNotIn("\x1b", err.getvalue())
        self.assertEqual(x.requested_color(["map", "--", "--color=always"]), "auto")

    def test_color_rpm_sanitizes_untrusted_metadata_and_aligns(self):
        report = {
            "kind": "rpm",
            "source": "bad\x1b]0;title\x07.rpm",
            "metadata": {"name": "bad\x1b[31mname", "summary": "sample"},
            "requires": ["need\x1b[2J"],
            "provides": [],
            "files": ["/usr/bin/a"],
            "scriptlets": "echo\x1b]0;bad\x07",
            "limitations": ["local only"],
            "warnings": ["bad\x1b[31m warning"],
        }
        plain = x.render(report, "overview", 20)
        styled = x.TerminalStyle(True).format(
            plain, report["warnings"], report["limitations"]
        )
        stripped = re.sub(r"\x1b\[[0-9;]*m", "", styled)
        self.assertEqual(plain, stripped)
        self.assertNotIn("\x1b", stripped)
        self.assertIn("\x1b[1;36mField", styled)
        self.assertIn("\x1b[33mNote:", styled)
        with patch.object(x, "rpm_report", return_value=report):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(x.main(["rpm", "fake.rpm", "--color", "always"]), 0)
            self.assertEqual(
                re.sub(r"\x1b\[[0-9;]*m", "", out.getvalue()), plain + "\n"
            )

    def test_color_json_saved_reports_and_stderr(self):
        class Terminal(io.StringIO):
            def isatty(self):
                return True

        self.write("main.py", "import os\n")
        for action in ("scan", "inspect"):
            stream = io.StringIO()
            with contextlib.redirect_stdout(stream):
                self.assertEqual(
                    x.main([action, str(self.root), "--json", "--color", "always"]), 0
                )
            self.assertNotIn("\x1b", stream.getvalue())
            json.loads(stream.getvalue())
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "report.txt"
            self.assertEqual(
                x.main(
                    ["scan", str(self.root), "--color", "always", "-o", str(output)]
                ),
                0,
            )
            self.assertNotIn("\x1b", output.read_text())
            json_output = Path(tmp) / "report.json"
            self.assertEqual(
                x.main(
                    [
                        "inspect",
                        str(self.root),
                        "--json",
                        "--color",
                        "always",
                        "-o",
                        str(json_output),
                    ]
                ),
                0,
            )
            self.assertNotIn("\x1b", json_output.read_text())
            json.loads(json_output.read_text())
            with contextlib.redirect_stderr(io.StringIO()) as err:
                self.assertEqual(
                    x.main(
                        ["scan", str(self.root), "--color", "never", "-o", str(output)]
                    ),
                    1,
                )
            self.assertIn("code-xray:", err.getvalue())
            self.assertNotIn("\x1b", err.getvalue())
        with patch.dict(os.environ, {"TERM": "xterm"}, clear=True):
            out, err = io.StringIO(), Terminal()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                self.assertEqual(x.main(["map", str(self.root / "missing")]), 1)
            self.assertIn("\x1b[31mcode-xray:", err.getvalue())
            self.assertEqual(out.getvalue(), "")
            out, err = Terminal(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                self.assertEqual(x.main(["map", str(self.root / "missing")]), 1)
            self.assertNotIn("\x1b", err.getvalue())

    def test_color_rpm_json_and_saved_output_remain_plain(self):
        report = {
            "kind": "rpm",
            "source": "fake.rpm",
            "metadata": {"name": "hello"},
            "requires": [],
            "provides": [],
            "files": [],
            "scriptlets": "",
            "limitations": ["local only"],
            "warnings": [],
        }
        with patch.object(x, "rpm_report", return_value=report):
            for mode in ("auto", "always", "never"):
                out = io.StringIO()
                with contextlib.redirect_stdout(out):
                    self.assertEqual(
                        x.main(["rpm", "fake.rpm", "--json", "--color", mode]), 0
                    )
                self.assertEqual(json.loads(out.getvalue()), report)
                self.assertNotIn("\x1b", out.getvalue())
            with tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / "rpm.txt"
                self.assertEqual(
                    x.main(["rpm", "fake.rpm", "--color", "always", "-o", str(path)]), 0
                )
                self.assertNotIn("\x1b", path.read_text())
                self.assertEqual(
                    path.read_text(), x.render(report, "overview", 20) + "\n"
                )

    def test_color_errors_neutralize_terminal_controls(self):
        with patch.object(
            x, "rpm_report", side_effect=ValueError("bad\x1b]0;title\x07")
        ):
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                self.assertEqual(x.main(["rpm", "fake.rpm", "--color", "always"]), 1)
        text = err.getvalue()
        self.assertTrue(text.startswith("\x1b[31mcode-xray:"))
        clean = re.sub(r"\x1b\[[0-9;]*m", "", text)
        self.assertNotIn("\x1b", clean)
        self.assertIn("bad", clean)

    def test_color_empty_report_and_warnings(self):
        plain = io.StringIO()
        colored = io.StringIO()
        with contextlib.redirect_stdout(plain):
            self.assertEqual(x.main(["map", str(self.root), "--color", "never"]), 0)
        with contextlib.redirect_stdout(colored):
            self.assertEqual(x.main(["map", str(self.root), "--color", "always"]), 0)
        self.assertIn("No files found.", colored.getvalue())
        self.assertEqual(
            re.sub(r"\x1b\[[0-9;]*m", "", colored.getvalue()), plain.getvalue()
        )
        self.write("oversize.py", "import os\n" * 100)
        colored = io.StringIO()
        with contextlib.redirect_stdout(colored):
            self.assertEqual(
                x.main(
                    ["map", str(self.root), "--max-bytes", "1", "--color", "always"]
                ),
                0,
            )
        self.assertIn("\x1b[33mWarning:", colored.getvalue())

    def test_terminal_controls_removed(self):
        self.assertNotIn("\x1b", x.safe_text("bad\x1b[2J"))


if __name__ == "__main__":
    unittest.main()
