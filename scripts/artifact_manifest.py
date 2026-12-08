#!/usr/bin/env python3
"""Create and verify the exact distribution inventory for a CI transfer."""

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

NAME = re.compile(r"^obversary_xray-[A-Za-z0-9_.+!-]+(?:\.tar\.gz|-py3-none-any\.whl)$")


def inventory(directory):
    entries = list(directory.iterdir())
    if len(entries) != 2 or any(not p.is_file() or p.is_symlink() for p in entries):
        raise ValueError("expected exactly two regular distribution files")
    if any(not NAME.fullmatch(p.name) for p in entries):
        raise ValueError("unexpected distribution filename")
    if (
        sum(p.name.endswith(".whl") for p in entries) != 1
        or sum(p.name.endswith(".tar.gz") for p in entries) != 1
    ):
        raise ValueError("expected one wheel and one source distribution")
    result = {}
    for path in sorted(entries):
        digest = hashlib.sha256()
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
        result[path.name] = {"size": path.stat().st_size, "sha256": digest.hexdigest()}
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("create", "verify"))
    parser.add_argument("directory", type=Path)
    parser.add_argument(
        "--manifest", help="producer manifest as JSON; required for verify"
    )
    args = parser.parse_args()
    try:
        actual = inventory(args.directory)
        if args.operation == "create":
            print(json.dumps(actual, sort_keys=True, separators=(",", ":")))
        else:
            if args.manifest is None:
                raise ValueError("--manifest is required for verify")
            expected = json.loads(args.manifest)
            if actual != expected:
                raise ValueError(
                    "distribution filenames, sizes, or SHA-256 digests differ"
                )
            print(json.dumps(actual, indent=2, sort_keys=True))
            print("Verified distribution filenames, sizes, and SHA-256 digests.")
    except (OSError, ValueError) as exc:
        print(f"artifact verification failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
