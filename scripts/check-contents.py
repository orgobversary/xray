"""Reject unexpected distribution members before installing or publishing."""

import re
import sys
import tarfile
import zipfile
from pathlib import Path

for filename in sys.argv[1:]:
    path = Path(filename)
    if path.suffix == ".whl":
        with zipfile.ZipFile(path) as wheel:
            names = {
                re.sub(r"^obversary_xray-[^/]+\.dist-info/", "metadata/", item)
                for item in wheel.namelist()
            }
        expected = {
            "code_xray.py",
            "xray_registry/__init__.py",
            "xray_registry/engineering.toml",
        } | {
            f"metadata/{item}"
            for item in (
                "METADATA",
                "WHEEL",
                "RECORD",
                "entry_points.txt",
                "top_level.txt",
                "licenses/LICENSE",
            )
        }
    else:
        prefix = path.name.removesuffix(".tar.gz") + "/"
        with tarfile.open(path) as archive:
            names = set()
            for member in archive:
                if member.name == prefix[:-1] and member.isdir():
                    continue
                if not member.name.startswith(prefix) or not (
                    member.isdir() or member.isfile()
                ):
                    sys.exit(f"Unexpected archive member: {member.name}")
                if member.isfile():
                    names.add(member.name.removeprefix(prefix))
        expected = {
            "code_xray.py",
            "pyproject.toml",
            "xray_registry/__init__.py",
            "xray_registry/engineering.toml",
            "LICENSE",
            "README.md",
            "PKG-INFO",
            "setup.cfg",
            "tests/test_xray.py",
            "tests/test_menu.py",
        } | {
            f"obversary_xray.egg-info/{item}"
            for item in (
                "PKG-INFO",
                "SOURCES.txt",
                "dependency_links.txt",
                "entry_points.txt",
                "requires.txt",
                "top_level.txt",
            )
        }
    if names != expected:
        sys.exit(
            f"{path.name}: unexpected {sorted(names - expected)}, missing {sorted(expected - names)}"
        )
