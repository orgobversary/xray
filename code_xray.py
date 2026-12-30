#!/usr/bin/env python3
"""Read-only source and RPM orientation. Python 3.11+, standard library only."""

import argparse
import ast
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import textwrap
import threading
import time
import tokenize
import tomllib
from collections import Counter
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

VERSION = "0.3.0"
SPDX_VALUE = re.compile(r"[A-Za-z0-9(][A-Za-z0-9.+(): \t-]{0,199}\Z")
SBOM_HINT = re.compile(r'"(?:spdxVersion|bomFormat)"\s*:')
PROVENANCE_HINT = re.compile(
    r'"(?:_type|predicateType)"\s*:\s*"https://(?:in-toto\.io/Statement|slsa\.dev/provenance)/'
)
ARCHIVE_TIMEOUT_SECONDS = 30
SKIP = {
    ".git",
    ".hg",
    ".svn",
    ".venv",
    "venv",
    "node_modules",
    "__pycache__",
    "dist",
    "build",
    ".next",
    ".wrangler",
    ".tox",
    ".mypy_cache",
    ".pytest_cache",
    "vendor",
    "site-packages",
    "target",
}
LOCKS = {
    "package-lock.json",
    "pnpm-lock.yaml",
    "yarn.lock",
    "Cargo.lock",
    "uv.lock",
    "poetry.lock",
}
EXTENSIONS = {
    ".py": "Python",
    ".ts": "TypeScript",
    ".tsx": "TypeScript/JSX",
    ".js": "JavaScript",
    ".jsx": "JavaScript/JSX",
    ".mjs": "JavaScript",
    ".go": "Go",
    ".rs": "Rust",
    ".c": "C",
    ".h": "C header",
    ".cpp": "C++",
    ".sh": "Shell",
    ".css": "CSS",
    ".html": "HTML",
    ".rst": "reStructuredText",
    ".md": "Markdown",
    ".sql": "SQL",
    ".json": "JSON",
    ".toml": "TOML",
    ".yaml": "YAML",
    ".yml": "YAML",
}


def run(argv, **kwargs):
    result = subprocess.run(argv, capture_output=True, timeout=90, **kwargs)
    if result.returncode:
        # Provider errors may echo credential-bearing URLs: don't echo stderr.
        raise ValueError(f"{argv[0]} failed (exit {result.returncode})")
    return result.stdout.decode("utf-8", errors="replace")


def secret_file(name):
    n = name.lower()
    return (
        n.startswith(".env")
        or n
        in {
            "credentials",
            "credentials.json",
            "id_rsa",
            "id_ed25519",
            ".netrc",
            ".npmrc",
            ".pypirc",
        }
        or n.endswith((".pem", ".key", ".p12", ".pfx"))
    )


def role(path):
    """Name-based clues only: these are explicitly not semantic conclusions."""
    p = Path(path)
    n = p.name.lower()
    parts = set(p.parts[:-1])
    if n.startswith(("readme", "license", "copying")) or "docs" in parts:
        return "Documentation"
    if n in {
        "package.json",
        "pyproject.toml",
        "cargo.toml",
        "go.mod",
        "setup.cfg",
        "setup.py",
    } or n.startswith("requirements"):
        return "Manifest"
    if n in {"makefile", "dockerfile", "compose.yaml", "compose.yml"} or n.endswith(
        ".spec"
    ):
        return "Build / packaging"
    if "tests" in parts or n.startswith("test_") or re.search(r"\.(test|spec)\.", n):
        return "Tests"
    if n in {"main.py", "__main__.py", "main.go", "main.rs", "cli.py"}:
        return "Entry candidate"
    if parts & {"api", "routes", "controllers"} or n in {"route.ts", "route.js"}:
        return "Request handling"
    if parts & {"clients", "adapters", "integrations"} or "transport" in n:
        return "External connection"
    if parts & {"components", "templates", "views"} or p.suffix in {
        ".tsx",
        ".jsx",
        ".css",
        ".html",
    }:
        return "Interface"
    if parts & {"db", "migrations", "drizzle"} or p.suffix == ".sql":
        return "Storage"
    if parts & {"services", "pipelines"}:
        return "Processing candidate"
    return "Source / configuration"


def evidence_line(text, key):
    return next((i for i, line in enumerate(text.splitlines(), 1) if key in line), 1)


def inspect_python(text, path, report, *, imports_only=False):
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError, RecursionError) as exc:
        report["warnings"].append(
            f"{path}: Python parsing failed ({type(exc).__name__})"
        )
        return
    for node in ast.walk(tree):
        if imports_only and not isinstance(node, (ast.Import, ast.ImportFrom)):
            continue
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            report["symbols"].append(
                {
                    "file": path,
                    "line": node.lineno,
                    "name": node.name,
                    "kind": "class" if isinstance(node, ast.ClassDef) else "function",
                    "evidence": "Python AST",
                }
            )
        elif isinstance(node, ast.Import):
            for a in node.names:
                report["imports"].append(
                    {
                        "file": path,
                        "line": node.lineno,
                        "module": a.name,
                        "evidence": "Python AST",
                    }
                )
        elif isinstance(node, ast.ImportFrom):
            report["imports"].append(
                {
                    "file": path,
                    "line": node.lineno,
                    "module": "." * node.level + (node.module or ""),
                    "names": [a.name for a in node.names],
                    "evidence": "Python AST",
                }
            )
        elif isinstance(node, ast.If) and isinstance(node.test, ast.Compare):
            t = node.test
            if (
                isinstance(t.left, ast.Name)
                and t.left.id == "__name__"
                and len(t.ops) == 1
                and isinstance(t.ops[0], ast.Eq)
                and len(t.comparators) == 1
                and isinstance(t.comparators[0], ast.Constant)
                and t.comparators[0].value == "__main__"
            ):
                report["entry_points"].append(
                    {
                        "file": path,
                        "line": node.lineno,
                        "value": "__main__ guard",
                        "evidence": "Python AST",
                    }
                )
        elif isinstance(node, ast.Call):
            # Syntactic call sites, deliberately not a resolved call graph.
            target = node.func
            if isinstance(target, (ast.Name, ast.Attribute)):
                report["calls"].append(
                    {
                        "file": path,
                        "line": node.lineno,
                        "target": ast.unparse(target),
                        "evidence": "Python AST; target not resolved",
                    }
                )


def inspect_manifest(text, path, report):
    name = Path(path).name

    def dep(ecosystem, package, version, group):
        report["dependencies"].append(
            {
                "file": path,
                "line": evidence_line(text, package),
                "ecosystem": ecosystem,
                "name": package,
                "requirement": str(version),
                "group": group,
                "evidence": "Manifest declaration",
            }
        )

    def entry(value, key):
        report["entry_points"].append(
            {
                "file": path,
                "line": evidence_line(text, key),
                "value": value,
                "evidence": "Manifest declaration",
            }
        )

    try:
        if name == "package.json":
            obj = json.loads(text)
            for group in (
                "dependencies",
                "devDependencies",
                "peerDependencies",
                "optionalDependencies",
            ):
                for k, v in obj.get(group, {}).items():
                    dep("npm", k, v, group)
            for k, v in obj.get("scripts", {}).items():
                report["commands"].append(
                    {
                        "file": path,
                        "line": evidence_line(text, k),
                        "name": k,
                        "command": v,
                        "evidence": "Manifest declaration; not executed",
                    }
                )
            for key in ("main", "module", "bin"):
                if key in obj:
                    entry(f"{key}: {obj[key]}", key)
        elif name == "pyproject.toml":
            obj = tomllib.loads(text)
            project = obj.get("project", {})
            for raw in project.get("dependencies", []):
                dep("Python", raw, "", "runtime")
            for group, items in project.get("optional-dependencies", {}).items():
                for raw in items:
                    dep("Python", raw, "", group)
            for k, v in project.get("scripts", {}).items():
                entry(f"{k} → {v}", k)
            poetry = obj.get("tool", {}).get("poetry", {})
            for k, v in poetry.get("dependencies", {}).items():
                dep("Poetry", k, v, "runtime")
            for group, config in poetry.get("group", {}).items():
                for k, v in config.get("dependencies", {}).items():
                    dep("Poetry", k, v, group)
        elif name == "Cargo.toml":
            obj = tomllib.loads(text)
            for group in ("dependencies", "dev-dependencies", "build-dependencies"):
                for k, v in obj.get(group, {}).items():
                    dep("Cargo", k, v, group)
        elif name.startswith("requirements") and name.endswith(".txt"):
            for line in text.splitlines():
                line = line.strip()
                if line and not line.startswith(("#", "-")):
                    dep("Python", line, "", "requirements")
        elif name == "go.mod":
            inside = False
            for line in text.splitlines():
                line = line.split("//")[0].strip()
                if line == "require (":
                    inside = True
                    continue
                if line == ")":
                    inside = False
                    continue
                match = re.match(r"(?:require\s+)?([^\s]+)\s+(v\S+)$", line)
                if match and (inside or line.startswith("require ")):
                    dep("Go", match[1], match[2], "require")
    except (ValueError, TypeError, AttributeError) as exc:
        report["warnings"].append(
            f"{path}: manifest parsing failed ({type(exc).__name__})"
        )


def scan(root, max_files=5000, max_bytes=262144, exclude=()):
    root = Path(root).expanduser().resolve()
    if not root.exists():
        raise ValueError("Path does not exist")
    report: dict[str, Any] = {
        "schema_version": 1,
        "kind": "source",
        "source": str(root),
        "files": [],
        "entry_points": [],
        "commands": [],
        "dependencies": [],
        "imports": [],
        "symbols": [],
        "calls": [],
        "signals": [],
        "warnings": [],
        "limitations": [
            "Roles are filename/path heuristics.",
            "Non-Python imports and provider signals are text matches, not semantic proof.",
            "Python calls are syntactic references, not a resolved execution graph.",
            "No repository code, build scripts, or package installation is executed.",
            "Common generated directories, lockfiles, environment/credential files, and symlinks are skipped. Other source may still contain sensitive text.",
            ".gitignore is not interpreted; use --exclude for extra directory names.",
            "Manifest evidence line numbers use the first text match; AST lines are exact.",
        ],
    }
    for row, text in inventory(root, max_files, max_bytes, exclude, report):
        if text is None:
            continue
        rel = row["path"]
        p = Path(rel)
        if p.suffix == ".py":
            inspect_python(text, rel, report)
        inspect_manifest(text, rel, report)
        if p.suffix.lower() in {".js", ".jsx", ".ts", ".tsx", ".mjs"}:
            for match in re.finditer(
                r"""(?:\bfrom\s*|\bimport\s*|\brequire\s*\(\s*)["']([^"']+)["']""",
                text,
            ):
                report["imports"].append(
                    {
                        "file": rel,
                        "line": text.count("\n", 0, match.start()) + 1,
                        "module": match[1],
                        "evidence": "Text match; may include comments",
                    }
                )
        for number, line in enumerate(text.splitlines(), 1):
            for label, pattern in [
                (
                    "OpenAI reference",
                    r"\bOPENAI_API_KEY\b|api\.openai\.com|/v1/agents/sessions",
                ),
                ("Ollama reference", r"\bOLLAMA_HOST\b|\bollama\b"),
                (
                    "HTTP request reference",
                    r"\bfetch\s*\(|\brequests\.(get|post)\s*\(",
                ),
            ]:
                if re.search(pattern, line):
                    report["signals"].append(
                        {
                            "file": rel,
                            "line": number,
                            "name": label,
                            "evidence": "Text match; source line omitted",
                        }
                    )
    return report


def inventory(root, max_files, max_bytes, exclude, report, *, lockfile_paths=False):
    skipped: Counter[str] = Counter()
    total_read = 0
    decoded_bytes = 0

    def walk_error(exc):
        report["warnings"].append(
            f"Directory unreadable ({type(exc).__name__}); inventory is incomplete"
        )

    def walk():
        if root.is_file():
            yield root
            return
        for parent, dirs, names in os.walk(root, followlinks=False, onerror=walk_error):
            dirs[:] = sorted(
                d
                for d in dirs
                if d not in SKIP
                and d not in exclude
                and not Path(parent, d).is_symlink()
            )
            for name in sorted(names):
                yield Path(parent, name)

    for p in walk():
        if len(report["files"]) >= max_files:
            report["warnings"].append(
                f"File limit reached ({max_files}); inventory is incomplete"
            )
            break
        if (
            p.is_symlink()
            or secret_file(p.name)
            or (p.name in LOCKS and not lockfile_paths)
        ):
            skipped["excluded"] += 1
            continue
        rel = p.name if root.is_file() else p.relative_to(root).as_posix()
        try:
            size = p.stat().st_size
            if not p.is_file():
                continue
            language = EXTENSIONS.get(p.suffix.lower(), "Other")
            row = {
                "path": rel,
                "bytes": size,
                "language": language,
                "role": role(rel),
                "evidence": "Filename/path heuristic",
                "content_scanned": False,
            }
            report["files"].append(row)
            yield row, None
            if p.name in LOCKS:
                # Engineering inspection recognizes the path, never its content.
                continue
            if size > max_bytes:
                skipped["oversize"] += 1
                continue
            if total_read + size > 32 * 1024 * 1024:
                skipped["total_byte_limit"] += 1
                continue
            with p.open("rb") as handle:
                raw = handle.read(max_bytes + 1)
            if len(raw) > max_bytes:
                skipped["oversize"] += 1
                continue
            total_read += len(raw)
            if b"\0" in raw:
                skipped["binary"] += 1
                continue
            try:
                text = raw.decode("utf-8")
            except UnicodeDecodeError:
                skipped["non_utf8"] += 1
                continue
            decoded_bytes += len(raw)
            row["content_scanned"] = True
            yield row, text
        except OSError as exc:
            report["warnings"].append(f"{rel}: unreadable ({type(exc).__name__})")
    report["summary"] = {
        "files": len(report["files"]),
        "languages": dict(
            Counter(row["language"] for row in report["files"]).most_common()
        ),
        "content_bytes_read": decoded_bytes,
        "skipped_content": dict(skipped),
    }
    if skipped:
        report["warnings"].append(
            "Some content was skipped; see summary.skipped_content"
        )


def bounded_json(text):
    """Parse JSON with bounded nesting and reject ambiguous objects."""
    # Bound nesting independently of the JSON parser's interpreter-specific limits.
    depth = 0
    in_string = False
    escaped = False
    for char in text:
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
        elif char == '"':
            in_string = True
        elif char in "[{":
            depth += 1
            if depth > 64:
                raise ValueError("JSON nesting limit")
        elif char in "]}":
            depth -= 1

    def unique_object(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("duplicate JSON key")
            result[key] = value
        return result

    def invalid_constant(value):
        raise ValueError("non-standard JSON constant")

    return json.loads(
        text, object_pairs_hook=unique_object, parse_constant=invalid_constant
    )


def sbom_document(text):
    """Recognize selected JSON document markers, without validating the schema."""
    try:
        document = bounded_json(text)
    except (ValueError, RecursionError):
        return None, bool(SBOM_HINT.search(text))
    if not isinstance(document, dict):
        return None, False
    version = document.get("spdxVersion")
    if (
        version in ("SPDX-2.2", "SPDX-2.3")
        and document.get("SPDXID") == "SPDXRef-DOCUMENT"
    ):
        return ("spdx_json", version), False
    version = document.get("specVersion")
    if document.get("bomFormat") == "CycloneDX" and version in (
        "1.4",
        "1.5",
        "1.6",
        "1.7",
    ):
        return ("cyclonedx_json", version), False
    return None, bool(
        "spdxVersion" in document or document.get("bomFormat") == "CycloneDX"
    )


def provenance_document(text):
    """Recognize SLSA v1 in-toto statement markers, not verify attestations."""
    try:
        document = bounded_json(text)
    except (ValueError, RecursionError):
        return False, bool(PROVENANCE_HINT.search(text))
    if not isinstance(document, dict):
        return False, False
    statement = document.get("_type")
    predicate = document.get("predicateType")
    candidate = (
        isinstance(statement, str)
        and statement.startswith("https://in-toto.io/Statement/")
    ) or (
        isinstance(predicate, str)
        and predicate.startswith("https://slsa.dev/provenance/")
    )
    match = (
        statement == "https://in-toto.io/Statement/v1"
        and predicate == "https://slsa.dev/provenance/v1"
        and isinstance(document.get("subject"), list)
        and isinstance(document.get("predicate"), dict)
    )
    return match, candidate and not match


def engineering_report(target, max_files, max_bytes, exclude):
    root = Path(target).expanduser()
    if root.is_symlink() or not root.is_dir():
        raise ValueError("inspect requires a local directory")
    root = root.resolve()
    registry = Path(__file__).resolve().parent / "xray_registry" / "engineering.toml"
    with registry.open("rb") as handle:
        rules = tomllib.load(handle)["rules"]
    report: dict[str, Any] = {
        "kind": "engineering",
        "schema_version": 1,
        "source": str(root),
        "files": [],
        "findings": [],
        "warnings": [],
        "limitations": [
            "Local declarations only. Hosted rules, successful runs, and publication require external evidence.",
            "Results cover recognized rules in inspected files. Generated directories, credentials and symlinks are skipped. Lockfiles are recognized by name only; their contents are not read.",
        ],
    }

    def record(rule, path, key=None, detail=None, method=None):
        report["findings"].append(
            {
                "domain": rule["domain"],
                "observation": detail or rule["observation"],
                "path": path,
                "key": key,
                "method": method or ("toml_key" if key else "path"),
                "limitation": rule.get(
                    "limitation",
                    "Configuration declaration only."
                    if key
                    else "Filename evidence only.",
                ),
            }
        )

    for row, text in inventory(
        root, max_files, max_bytes, exclude, report, lockfile_paths=True
    ):
        path = row["path"]
        if text is None:
            for rule in rules:
                if rule.get("path") == path or rule.get("filename") == Path(path).name:
                    record(rule, path)
            continue
        if Path(path).suffix.lower() == ".json":
            sbom, incomplete = sbom_document(text)
            if sbom:
                kind, version = sbom
                rule = next((r for r in rules if r.get("sbom_format") == kind), None)
                if rule:
                    record(
                        rule,
                        path,
                        rule["sbom_key"],
                        f"{rule['observation']} {version}",
                        "json_fields",
                    )
            elif incomplete:
                report["warnings"].append(
                    f"{path}: malformed, unsupported, or incomplete SBOM candidate"
                )
            provenance, incomplete = provenance_document(text)
            if provenance:
                rule = next(
                    (r for r in rules if r.get("provenance_format") == "slsa_v1"), None
                )
                if rule:
                    record(
                        rule,
                        path,
                        "_type, predicateType, subject, predicate",
                        method="json_fields",
                    )
            elif incomplete:
                report["warnings"].append(
                    f"{path}: malformed, unsupported, or incomplete provenance candidate"
                )
        if Path(path).suffix == ".py":
            rule = next(
                (r for r in rules if r.get("source_tag") == "SPDX-License-Identifier"),
                None,
            )
            if rule:
                try:
                    tokens = list(tokenize.generate_tokens(io.StringIO(text).readline))
                except (tokenize.TokenError, IndentationError, SyntaxError):
                    report["warnings"].append(
                        f"{path}: Python tokenization failed; SPDX comments unknown"
                    )
                else:
                    for token in tokens:
                        if token.type != tokenize.COMMENT:
                            continue
                        match = re.fullmatch(
                            r"#\s*SPDX-License-Identifier:\s*(.*?)\s*", token.string
                        )
                        if match and SPDX_VALUE.fullmatch(match[1]):
                            record(
                                rule,
                                path,
                                "SPDX-License-Identifier",
                                f"SPDX declaration: {match[1]} (line {token.start[0]})",
                                "source_comment",
                            )
                        elif match:
                            report["warnings"].append(
                                f"{path}:{token.start[0]}: empty or unsupported SPDX declaration"
                            )
        if path != "pyproject.toml":
            continue
        try:
            metadata = tomllib.loads(text)
        except tomllib.TOMLDecodeError:
            report["warnings"].append(
                "pyproject.toml: malformed TOML; declarations unknown"
            )
            continue
        for rule in rules:
            key = rule.get("toml_key")
            if not key:
                continue
            value: Any = metadata
            for part in key.split("."):
                value = value.get(part) if isinstance(value, dict) else None
            if rule.get("value_type") == "spdx_declaration":
                if isinstance(value, str) and SPDX_VALUE.fullmatch(value):
                    record(rule, path, key, f"SPDX declaration: {value}", "toml_value")
                elif value is not None:
                    report["warnings"].append(
                        "pyproject.toml: project.license is empty or unsupported as an SPDX declaration"
                    )
                continue
            if not isinstance(value, dict):
                continue
            if key == "project.scripts":
                for name, entry in sorted(value.items()):
                    if isinstance(entry, str):
                        record(rule, path, key, f"Console script {name} = {entry}")
            else:
                record(rule, path, key)
    del report["files"]
    return report


def remote_scan(url, options):
    parsed = urlsplit(url)
    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or parsed.username
        or parsed.password
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError(
            "Use an HTTPS repository clone URL without credentials, query, or fragment"
        )
    if not shutil.which("git"):
        raise ValueError("Remote inspection requires git")
    with tempfile.TemporaryDirectory(prefix="code-xray-") as tmp:
        repo = str(Path(tmp, "repo"))
        source = Path(tmp, "source")
        source.mkdir()
        env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_LFS_SKIP_SMUDGE="1")
        run(
            [
                "git",
                "-c",
                "core.hooksPath=/dev/null",
                "-c",
                "core.fsmonitor=false",
                "-c",
                "protocol.file.allow=never",
                "clone",
                "--depth=1",
                "--no-checkout",
                "--",
                url,
                repo,
            ],
            env=env,
        )
        commit = run(["git", "-C", repo, "rev-parse", "HEAD"], env=env).strip()
        # Stream archive members without extraction of links, devices, or traversal paths.
        deadline = time.monotonic() + ARCHIVE_TIMEOUT_SECONDS
        proc = subprocess.Popen(
            [
                "git",
                "-C",
                repo,
                "-c",
                "core.hooksPath=/dev/null",
                "archive",
                "--format=tar",
                "HEAD",
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            env=env,
        )
        assert proc.stdout is not None  # stdout is piped above
        # Killing the pipe writer wakes tarfile even when it is waiting for bytes.
        watchdog = threading.Timer(max(0, deadline - time.monotonic()), proc.kill)
        watchdog.start()
        total = count = 0
        limited = False
        try:
            with tarfile.open(fileobj=proc.stdout, mode="r|") as archive:
                for member in archive:
                    if time.monotonic() >= deadline:
                        break
                    parts = Path(member.name).parts
                    if (
                        not member.isfile()
                        or Path(member.name).is_absolute()
                        or ".." in parts
                        or set(parts[:-1]) & (SKIP | set(options.exclude))
                        or secret_file(parts[-1])
                        or parts[-1] in LOCKS
                    ):
                        continue
                    if member.size > options.max_bytes:
                        continue
                    if (
                        count >= options.max_files
                        or total + member.size > 32 * 1024 * 1024
                    ):
                        limited = True
                        break
                    target = source / member.name
                    target.parent.mkdir(parents=True, exist_ok=True)
                    stream = archive.extractfile(member)
                    if stream:
                        target.write_bytes(stream.read())
                        total += member.size
                        count += 1
            if not limited and proc.wait(timeout=max(0, deadline - time.monotonic())):
                raise ValueError("git archive failed")
        except (tarfile.TarError, OSError, ValueError, subprocess.TimeoutExpired):
            # A killed producer can surface as a truncated tar or a nonzero exit.
            if time.monotonic() < deadline:
                raise
        finally:
            watchdog.cancel()
            watchdog.join()
            if proc.poll() is None:
                proc.kill()
            proc.wait()
            proc.stdout.close()
        if time.monotonic() >= deadline:
            raise ValueError(
                f"git archive timed out after {ARCHIVE_TIMEOUT_SECONDS:g} seconds"
            )
        result = scan(source, options.max_files, options.max_bytes, options.exclude)
        result["source"] = url
        result["commit"] = commit
        result["warnings"].append(
            "Remote scan: default branch only; links, submodules, LFS payloads, oversized files and generated directories are omitted before scanning. Inventory covers materialized files only."
        )
        if limited:
            result["warnings"].append(
                "Remote materialization limit reached; source is incomplete"
            )
        return result


def rpm_report(target, installed=False):
    if not shutil.which("rpm"):
        raise ValueError("RPM inspection requires the rpm command")
    if not installed:
        p = Path(target).expanduser().resolve()
        if not p.is_file():
            raise ValueError(
                "RPM file does not exist; use --installed for an installed package name"
            )
        target = str(p)
    elif target.startswith("-"):
        raise ValueError("Invalid package name")
    base = ["rpm", "-q" if installed else "-qp"]
    metadata = run(
        base + ["--qf", "%{NAME}\n%{VERSION}-%{RELEASE}\n%{ARCH}\n%{SUMMARY}\n", target]
    ).splitlines()
    return {
        "schema_version": 1,
        "kind": "rpm",
        "source": target,
        "metadata": dict(
            zip(("name", "version_release", "arch", "summary"), metadata, strict=False)
        ),
        "requires": run(base + ["--requires", target]).splitlines(),
        "provides": run(base + ["--provides", target]).splitlines(),
        "files": run(base + ["--list", target]).splitlines(),
        "scriptlets": run(base + ["--scripts", target]),
        "limitations": [
            "RPM metadata and scriptlet text only; nothing is installed or executed.",
            "An RPM payload is not necessarily source code. This report does not verify package trust or provenance.",
        ],
    }


def safe_text(value):
    # Keep terminal control characters from repository-controlled strings inert.
    return "".join(c if c.isprintable() else " " for c in str(value))


class TerminalStyle:
    """Apply trusted SGR sequences to already rendered, sanitized text."""

    CODES = {
        "title": "1;35",
        "heading": "36",
        "header": "1;36",
        "symbol": "32",
        "accent": "90",
        "warning": "33",
        "error": "31",
        "note": "90",
    }

    def __init__(self, enabled=False):
        self.enabled = enabled

    def paint(self, role, value):
        value = safe_text(value)
        if not self.enabled or not value.strip():
            return value
        return f"\x1b[{self.CODES[role]}m{value}\x1b[0m"

    def heading(self, line):
        match = re.fullmatch(r"(.*?)( \([0-9]+\))", line)
        if match:
            return self.paint("heading", match[1]) + self.paint("accent", match[2])
        return self.paint("heading", line)

    def import_line(self, line):
        match = re.fullmatch(r"(  )(.+):(\d+)(  )(.*)", line)
        if not match:
            return None
        indent, path, number, spaces, declaration = match.groups()
        prefix = indent + path + ":" + self.paint("accent", number) + spaces
        if declaration.startswith("imports "):
            return (
                prefix
                + self.paint("heading", "imports")
                + " "
                + self.paint("symbol", declaration[len("imports ") :])
            )
        parts = re.fullmatch(r"from (.*?) import (.*)", declaration)
        if parts:
            return (
                prefix
                + self.paint("heading", "from")
                + " "
                + self.paint("symbol", parts[1])
                + " "
                + self.paint("heading", "import")
                + " "
                + self.paint("symbol", parts[2])
            )
        return None

    def references(self, line):
        return re.sub(
            r"(?<=:)([0-9]+)(?=\]|\s|$)",
            lambda match: self.paint("accent", match[0]),
            line,
        )

    def format(self, text, warnings=(), limitations=()):
        if not self.enabled:
            return text
        warning_lines = {safe_text(item) for item in warnings}
        limitation_lines = {safe_text(item) for item in limitations}
        section_names = set(MAP_GROUPS.values()) | {
            "Python imports",
            "Requires",
            "Provides",
            "Files",
            "File roles · inferred",
            "Entry points · evidence",
            "Declared commands · never executed",
            "Dependencies · declared",
            "Imports",
            "Python symbols · AST",
            "Python calls · unresolved targets",
            "Integration clues · text matches",
        }
        output = []
        symbol_table = False
        table_rows = False
        for raw in text.split("\n"):
            line = safe_text(raw)
            if line.startswith(("Code X-Ray ", "Project map · ")):
                output.append(self.paint("title", line))
            elif (
                line.startswith("Warning:")
                or line in warning_lines
                or (line.startswith("Note: ") and line[6:] in warning_lines)
            ):
                output.append(self.paint("warning", line))
            elif (
                line.startswith("Note: ")
                or line in limitation_lines
                or line
                in {
                    "Groups are inferred from file and folder names.",
                    "Folder counts include inventoried files in subfolders.",
                    "Python AST declarations; imports are not resolved or confirmed to run.",
                }
            ):
                output.append(self.paint("note", line))
            elif line.startswith(("What  ", "Field  ")):
                table_rows = True
                output.append(self.paint("header", line))
            elif line and set(line.replace(" ", "")) == {"─"}:
                output.append(line)
            elif (
                line.startswith("Engineering findings:")
                or line.startswith("Root files:")
                or line == "Scriptlets (text only)"
            ):
                output.append(self.heading(line))
            elif any(line.startswith(name + " (") for name in section_names):
                symbol_table = line.startswith(("Imports (", "Python symbols · AST ("))
                table_rows = False
                output.append(self.heading(line))
            elif (highlighted := self.import_line(line)) is not None:
                output.append(highlighted)
            elif table_rows and symbol_table and line and not line.startswith("…"):
                first = line[:24]
                visible = first.rstrip()
                output.append(
                    self.paint("symbol", visible)
                    + first[len(visible) :]
                    + self.references(line[24:])
                )
            else:
                if not line:
                    table_rows = False
                output.append(self.references(line))
        return "\n".join(output)


def color_enabled(mode, stream):
    if mode == "always":
        return True
    if mode == "never":
        return False
    return (
        "NO_COLOR" not in os.environ
        and os.environ.get("TERM", "") not in ("", "dumb")
        and stream.isatty()
    )


def table(headers, rows):
    widths = [24 if i == 0 else 58 for i in range(len(headers))]
    output = [
        "  ".join(h.ljust(w) for h, w in zip(headers, widths, strict=False)),
        "  ".join("─" * w for w in widths),
    ]
    for row in rows:
        cells = [
            textwrap.wrap(safe_text(v), width=w, break_long_words=True) or [""]
            for v, w in zip(row, widths, strict=False)
        ]
        for i in range(max(map(len, cells))):
            output.append(
                "  ".join(
                    (c[i] if i < len(c) else "").ljust(w)
                    for c, w in zip(cells, widths, strict=False)
                ).rstrip()
            )
    return "\n".join(output)


def render(report, section, limit):
    lines = [f"Code X-Ray {VERSION} · {safe_text(report['source'])}"]
    if report["kind"] == "engineering":
        findings = report["findings"]
        lines.append(f"Engineering findings: {len(findings)} (showing up to {limit})")
        for finding in findings[:limit]:
            location = finding["path"]
            if finding["key"]:
                location += " [" + finding["key"] + "]"
            lines.append(
                safe_text(
                    f"{finding['domain']} | {finding['observation']} | {location}"
                )
            )
        lines.extend(
            safe_text(message) for message in report["warnings"] + report["limitations"]
        )
        return "\n".join(lines)
    if report["kind"] == "rpm":
        lines.append(table(["Field", "Value"], report["metadata"].items()))
        rpm_groups = [
            ("Requires", report["requires"]),
            ("Provides", report["provides"]),
            ("Files", report["files"]),
        ]
        for title, items in rpm_groups:
            lines.append(f"\n{title} ({len(items)})")
            lines.extend(safe_text(x) for x in items[:limit])
            if len(items) > limit:
                lines.append(f"… {len(items) - limit} more; use --json for all")
        lines.append("\nScriptlets (text only)\n" + safe_text(report["scriptlets"]))
    else:
        s = report["summary"]
        lines.append(
            f"{s['files']} files · "
            + ", ".join(f"{k}: {v}" for k, v in s["languages"].items())
        )
        groups = {
            "files": (
                "File roles · inferred",
                [(x["role"], x["path"]) for x in report["files"]],
            ),
            "entries": (
                "Entry points · evidence",
                [
                    (x["value"], f"{x['file']}:{x['line']}")
                    for x in report["entry_points"]
                ],
            ),
            "commands": (
                "Declared commands · never executed",
                [
                    (x["name"], f"{x['command']} [{x['file']}:{x['line']}]")
                    for x in report["commands"]
                ],
            ),
            "deps": (
                "Dependencies · declared",
                [
                    (
                        x["name"],
                        f"{x['requirement']} ({x['group']}) [{x['file']}:{x['line']}]",
                    )
                    for x in report["dependencies"]
                ],
            ),
            "imports": (
                "Imports",
                [(x["module"], f"{x['file']}:{x['line']}") for x in report["imports"]],
            ),
            "symbols": (
                "Python symbols · AST",
                [
                    (x["name"], f"{x['kind']} [{x['file']}:{x['line']}]")
                    for x in report["symbols"]
                ],
            ),
            "calls": (
                "Python calls · unresolved targets",
                [(x["target"], f"{x['file']}:{x['line']}") for x in report["calls"]],
            ),
            "signals": (
                "Integration clues · text matches",
                [(x["name"], f"{x['file']}:{x['line']}") for x in report["signals"]],
            ),
        }
        for key, (title, rows) in groups.items():
            if section not in ("overview", key):
                continue
            lines.append(
                f"\n{title} ({len(rows)})\n"
                + table(["What", "Where / details"], rows[:limit])
            )
            if len(rows) > limit:
                lines.append(f"… {len(rows) - limit} more; use --limit or --json")
    for item in report.get("warnings", []) + report["limitations"]:
        lines.append("Note: " + safe_text(item))
    return "\n".join(lines)


def positive(value):
    value = int(value)
    if value < 1:
        raise argparse.ArgumentTypeError("must be positive")
    return value


def map_limit(value):
    value = positive(value)
    if value > 5:
        raise argparse.ArgumentTypeError("must be between 1 and 5")
    return value


MAP_GROUPS = {
    "documentation": "Documentation",
    "manifest": "Manifest",
    "build-packaging": "Build / packaging",
    "tests": "Tests",
    "entry-candidate": "Entry candidate",
    "request-handling": "Request handling",
    "external-connection": "External connection",
    "interface": "Interface",
    "storage": "Storage",
    "processing-candidate": "Processing candidate",
    "source-configuration": "Source / configuration",
}


def project_map(
    target, max_files, max_bytes, exclude, limit, group=None, show_all=False, view=None
):
    root = Path(target).expanduser()
    if root.is_symlink() or not root.is_dir():
        raise ValueError("map requires a local directory")
    root = root.resolve()
    report: dict[str, Any] = {
        "files": [],
        "warnings": [],
        "imports": [],
        "symbols": [],
        "entry_points": [],
        "calls": [],
    }
    for row, text in inventory(root, max_files, max_bytes, exclude, report):
        if view == "imports" and text is not None and Path(row["path"]).suffix == ".py":
            inspect_python(text, row["path"], report, imports_only=True)
    groups: dict[str, list[str]] = {}
    for row in report["files"]:
        groups.setdefault(row["role"], []).append(row["path"])
    lines = [f"Project map · {safe_text(root)}"]
    if view == "imports":
        imports = sorted(
            report["imports"],
            key=lambda item: (
                item["file"],
                item["line"],
                item["module"],
                item.get("names", []),
            ),
        )
        shown = len(imports) if show_all else min(len(imports), 20)
        lines.append(f"\nPython imports ({len(imports)})")
        if not imports:
            lines.append("  No Python imports found.")
        for item in imports[:shown]:
            if "names" in item:
                declaration = f"from {item['module']} import {', '.join(item['names'])}"
            else:
                declaration = f"imports {item['module']}"
            lines.append(
                f"  {safe_text(item['file'])}:{item['line']}  {safe_text(declaration)}"
            )
        if len(imports) > shown:
            lines.append(f"  +{len(imports) - shown} more (use --all)")
    elif view == "folders":
        counts: Counter[tuple[str, ...]] = Counter()
        root_files = 0
        for row in report["files"]:
            parts = Path(row["path"]).parts[:-1]
            if not parts:
                root_files += 1
            for depth in range(1, len(parts) + 1):
                counts[parts[:depth]] += 1
        folders = sorted(counts)
        shown = len(folders) if show_all else min(len(folders), 20)
        lines.append(f"\nRoot files: {root_files}")
        if not folders:
            lines.append("No inventoried folders.")
        for parts in folders[:shown]:
            lines.append(
                f"{'  ' * len(parts)}{safe_text(parts[-1])}/ ({counts[parts]})"
            )
        if len(folders) > shown:
            lines.append(f"  +{len(folders) - shown} more folders (use --all)")
    elif group:
        name = MAP_GROUPS[group]
        paths = sorted(groups.get(name, []))
        lines.append(f"\n{name} ({len(paths)})")
        if not paths:
            lines.append("  No files in this group.")
        shown = len(paths) if show_all else min(len(paths), 20)
        lines.extend(f"  {safe_text(path)}" for path in paths[:shown])
        if len(paths) > shown:
            lines.append(f"  +{len(paths) - shown} more (use --all)")
    else:
        if not groups:
            lines.append("No files found.")
        for name, paths in sorted(groups.items()):
            paths.sort()
            lines.append(f"\n{name} ({len(paths)})")
            lines.extend(f"  {safe_text(path)}" for path in paths[:limit])
            if len(paths) > limit:
                lines.append(f"  +{len(paths) - limit} more")
    for warning in report["warnings"]:
        if warning != "Some content was skipped; see summary.skipped_content":
            lines.append("Warning: " + safe_text(warning))
    skipped = report["summary"]["skipped_content"]
    for reason, count in sorted(skipped.items()):
        if reason != "excluded":
            lines.append(
                f"Warning: {count} file(s) skipped content ({reason.replace('_', ' ')})"
            )
    if view == "imports":
        lines.append(
            "\nPython AST declarations; imports are not resolved or confirmed to run."
        )
    elif view == "folders":
        lines.append("\nFolder counts include inventoried files in subfolders.")
    else:
        lines.append("\nGroups are inferred from file and folder names.")
    return "\n".join(lines)


def requested_color(arguments):
    """Find an explicit mode even when argparse cannot complete parsing."""
    mode = "auto"
    for index, argument in enumerate(arguments):
        if argument == "--":
            break
        if argument.startswith("--color="):
            value = argument.partition("=")[2]
        elif argument == "--color" and index + 1 < len(arguments):
            value = arguments[index + 1]
        else:
            continue
        if value in ("auto", "always", "never"):
            mode = value
    return mode


# Orb adapted from Bruce Banner's 02-xray-orb (MIT, copyright 2026 bmo).
# See docs/terminal-menu.md for the pinned source and attribution.
MENU_ORB = (
    "                    .       .",
    "                .-'''''-.",
    "             .-'   /|\\   '-.",
    "            /  .--' | '--.  \\",
    "       ----+---(----+----)---+----",
    "            \\  '--. | .--'  /",
    "             '-.   \\|/   .-'",
    "                '-.....-'",
    "                    .",
    "       X R A Y   /   source inspection",
    "       Inspect first. Never execute.",
)
MENU_ACTIONS = {
    "1": ("scan", "Source files / local path or HTTPS Git"),
    "2": ("inspect", "Engineering declarations / local path"),
    "3": ("map", "File groups, folders and Python imports"),
    "4": ("rpm", "Package metadata and scriptlet text"),
}


def interactive_terminal():
    return sys.stdin.isatty() and sys.stdout.isatty()


def menu_unicode():
    try:
        "╭─╮│╰╯".encode(sys.stdout.encoding or "utf-8")
    except (UnicodeError, LookupError):
        return False
    return True


def menu_screen(style, *, columns=80, rows=24, unicode=True):
    """Render trusted menu labels; no filesystem or inspection work occurs here."""
    body = [("title", f"XRAY {VERSION} / INSPECTION DESK"), ("note", "")]
    if columns >= 60 and rows >= 24:
        body.extend(("title", line) for line in MENU_ORB)
    else:
        body.append(("note", "Inspect first. Never execute."))
    body.append(("note", ""))
    body.extend(
        (
            "heading",
            f"[{key}] {('RPM' if action == 'rpm' else action.capitalize()):<9} {description}",
        )
        for key, (action, description) in MENU_ACTIONS.items()
    )
    body.append(("heading", "[H] Help       [V] Version       [Q] Quit"))
    if columns < 60:
        return "\n".join(
            style.paint(role, part)
            for role, line in body
            for part in (
                textwrap.wrap(line, width=max(1, columns), break_on_hyphens=False)
                or [""]
            )
        )
    tl, tr, bl, br, horizontal, vertical = "╭╮╰╯─│" if unicode else "++++-|"
    lines = [style.paint("heading", tl + horizontal * 58 + tr)]
    for role, line in body:
        lines.append(
            style.paint("heading", vertical + " ")
            + style.paint(role, line.ljust(56))
            + style.paint("heading", " " + vertical)
        )
    lines.append(style.paint("heading", bl + horizontal * 58 + br))
    return "\n".join(lines)


def menu_prompt(label, *, default=None):
    """Keep prompt text trusted, and treat the complete answer as one value."""
    columns = max(1, shutil.get_terminal_size().columns)
    if default is not None:
        label += f" [Enter: {default}]"
    print(textwrap.fill(label, width=columns, break_on_hyphens=False))
    return input("> " if columns >= 2 else ">").strip()


def menu_target(action):
    label = (
        "RPM file or installed package name; :back returns."
        if action == "rpm"
        else "Target path"
        + (" or HTTPS Git clone URL" if action == "scan" else "")
        + "; :back returns. Spaces need no quotes."
    )
    while True:
        target = menu_prompt(label, default="." if action != "rpm" else None)
        if target == ":back":
            return None
        if not target and action != "rpm":
            return "."
        if not target or not all(char.isprintable() for char in target):
            print("Enter a target without terminal control characters.")
            continue
        return target


def menu_choice(label, choices, *, default="1"):
    while True:
        choice = menu_prompt(label + " :back returns.", default=default).lower()
        if choice == ":back":
            return None
        choice = choice or default
        if choice in choices:
            return choice
        print("Choose one of: " + ", ".join(choices) + ".")


def run_menu(parser, mode):
    """Dispatch explicit menu choices through the existing command parser."""
    style = TerminalStyle(color_enabled(mode, sys.stdout))
    try:
        while True:
            size = shutil.get_terminal_size()
            print(
                menu_screen(
                    style, columns=size.columns, rows=size.lines, unicode=menu_unicode()
                )
            )
            selection = (
                input("Choice > " if size.columns >= 9 else "> ").strip().lower()
            )
            if selection in ("q", "quit", "exit"):
                return 0
            if selection in ("h", "help", "v", "version"):
                print(parser.format_help() if selection in ("h", "help") else VERSION)
            elif selection in MENU_ACTIONS:
                action, description = MENU_ACTIONS[selection]
                flags = []
                if action == "rpm":
                    source = menu_choice(
                        "RPM source: [1] File  [2] Installed package", ("1", "2")
                    )
                    if source is None:
                        continue
                    if source == "2":
                        flags.append("--installed")
                elif action == "map":
                    view = menu_choice(
                        "Map view: [1] Groups  [2] Folders  [3] Python imports",
                        ("1", "2", "3"),
                    )
                    if view is None:
                        continue
                    if view != "1":
                        flags.extend(
                            ("--view", "folders" if view == "2" else "imports")
                        )
                target = menu_target(action)
                if target is None:
                    continue
                print(style.paint("title", f"XRAY / {action.upper()}"))
                print(style.paint("note", description))
                # The target is one literal argument, including spaces or leading '-'.
                # No shell, command string, target import, or target execution is added.
                status = main([action, "--color", mode, *flags, "--", target])
                if status:
                    print(
                        style.paint(
                            "warning", "Inspection failed; see the error above."
                        )
                    )
            else:
                print("Choose 1-4, H for help, V for version, or Q to quit.")
                continue
            menu_prompt("Press Enter to return to the menu.")
    except EOFError:
        print()
        return 0
    except KeyboardInterrupt:
        print("\nCancelled.", file=sys.stderr)
        return 130


def main(argv=None):
    arguments = list(sys.argv[1:] if argv is None else argv)
    if not arguments and interactive_terminal():
        arguments = ["menu"]

    class Parser(argparse.ArgumentParser):
        def error(self, message):
            self.print_usage(sys.stderr)
            error = f"{self.prog}: error: {safe_text(message)}"
            style = TerminalStyle(color_enabled(requested_color(arguments), sys.stderr))
            self.exit(2, style.paint("error", error) + "\n")

    parser = Parser(description=__doc__)
    parser.add_argument("--version", action="version", version=VERSION)
    sub = parser.add_subparsers(dest="action", required=True)
    menu = sub.add_parser(
        "menu", help="Open the interactive ANSI inspection desk (terminal only)"
    )
    source = sub.add_parser(
        "scan",
        help="Inspect a local path or HTTPS GitHub/GitLab clone URL",
        epilog="For remote scans, file and byte limits apply after cloning, so scan a local checkout if you have strict bandwidth or disk budgets.",
    )
    source.add_argument("target", nargs="?", default=".")
    source.add_argument(
        "--section",
        choices=[
            "overview",
            "files",
            "entries",
            "commands",
            "deps",
            "imports",
            "symbols",
            "calls",
            "signals",
        ],
        default="overview",
    )
    inspect = sub.add_parser(
        "inspect", help="Inspect engineering declarations in a local checkout"
    )
    inspect.add_argument("target", nargs="?", default=".")
    mapping = sub.add_parser(
        "map",
        help="Show likely file groups in a local project",
        description="Explore local project groups, folders, and Python import declarations. Example: code-xray map . --view imports",
    )
    mapping.add_argument("target", nargs="?", default=".")
    mapping.add_argument(
        "--limit",
        type=map_limit,
        default=None,
        help="example paths per group (1–5; default: 5)",
    )
    mapping.add_argument(
        "--group", choices=MAP_GROUPS, help="show paths in one inferred group"
    )
    mapping.add_argument(
        "--view",
        choices=("folders", "imports"),
        help="show folders or Python import declarations",
    )
    mapping.add_argument(
        "--all", action="store_true", help="show all rows in a detail view"
    )
    for command in (source, inspect, mapping):
        command.add_argument("--max-files", type=positive, default=5000)
        command.add_argument(
            "--max-bytes",
            type=positive,
            default=262144,
            help="maximum bytes read per file",
        )
        command.add_argument(
            "--exclude",
            action="append",
            default=[],
            help="extra directory basename to omit (repeatable)",
        )
    package = sub.add_parser(
        "rpm", help="Query an RPM file or installed RPM; never install it"
    )
    package.add_argument("target")
    package.add_argument("--installed", action="store_true")
    for p in (source, package, inspect):
        p.add_argument(
            "--json",
            action="store_true",
            help="complete machine-readable report; --section affects tables only",
        )
        p.add_argument(
            "--limit", type=positive, default=20, help="rows per table section"
        )
        p.add_argument(
            "-o",
            "--output",
            type=Path,
            help="write report, refuse an existing output file",
        )
    for command in (source, inspect, mapping, package, menu):
        command.add_argument(
            "--color",
            choices=("auto", "always", "never"),
            default="auto",
            help="terminal colors: auto, always, or never (default: auto)",
        )
    args = parser.parse_args(arguments)
    if args.action == "menu":
        if not interactive_terminal():
            menu.error(
                "menu requires interactive stdin and stdout; use scan, inspect, map, or rpm in scripts"
            )
        return run_menu(parser, args.color)
    if args.action == "map":
        if args.group and args.view:
            mapping.error("--group and --view cannot be combined")
        if args.all and not (args.group or args.view):
            mapping.error("--all requires --group or --view")
        if (args.group or args.view) and args.limit is not None:
            mapping.error("--limit applies only to the overview")
    try:
        if args.action == "map":
            output = project_map(
                args.target,
                args.max_files,
                args.max_bytes,
                args.exclude,
                args.limit if args.limit is not None else 5,
                args.group,
                args.all,
                args.view,
            )
            print(TerminalStyle(color_enabled(args.color, sys.stdout)).format(output))
            return 0
        if args.action == "rpm":
            result = rpm_report(args.target, args.installed)
        elif args.action == "inspect":
            result = engineering_report(
                args.target, args.max_files, args.max_bytes, args.exclude
            )
        elif urlsplit(args.target).scheme in ("http", "https", "ssh", "git"):
            result = remote_scan(args.target, args)
        else:
            result = scan(args.target, args.max_files, args.max_bytes, args.exclude)
        output = (
            json.dumps(result, indent=2, ensure_ascii=True)
            if args.json
            else render(result, getattr(args, "section", "overview"), args.limit)
        )
        if args.output:
            with args.output.expanduser().open("x", encoding="utf-8") as handle:
                handle.write(output + "\n")
        else:
            if not args.json:
                output = TerminalStyle(color_enabled(args.color, sys.stdout)).format(
                    output, result.get("warnings", ()), result.get("limitations", ())
                )
            print(output)
        return 0
    except (ValueError, OSError, subprocess.TimeoutExpired, tarfile.TarError) as exc:
        message = f"code-xray: {safe_text(exc)}"
        print(
            TerminalStyle(color_enabled(args.color, sys.stderr)).paint(
                "error", message
            ),
            file=sys.stderr,
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
