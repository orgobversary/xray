#!/usr/bin/env bash
# Run from the XRAY checkout with build and twine installed.
set -euo pipefail
root=$(pwd -P)
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
mkdir -p "$tmp/direct" "$tmp/rebuilt" "$tmp/demo"
uv build --sdist --build-constraints constraints/build.txt --out-dir "$tmp/direct" .
uv build --wheel --build-constraints constraints/build.txt --out-dir "$tmp/direct" .
uv build --wheel --build-constraints constraints/build.txt --out-dir "$tmp/rebuilt" "$tmp"/direct/*.tar.gz
python -m twine check --strict "$tmp"/direct/* "$tmp"/rebuilt/*.whl
python scripts/check-contents.py "$tmp"/direct/* "$tmp"/rebuilt/*.whl
cd "$tmp"
unset PYTHONPATH
printf 'import os\ndef hello():\n    return 42\n' > demo/example.py
printf '[tool.ruff]\n' > demo/pyproject.toml
python "$root/code_xray.py" inspect demo --json -o engineering.json
python "$root/code_xray.py" map demo > expected.map
python "$root/code_xray.py" map demo --group manifest --all > expected-group.map
python "$root/code_xray.py" map demo --view folders --all > expected-folders.map
python "$root/code_xray.py" map demo --view imports --all > expected-imports.map
python -c 'import json; assert any(r["key"] == "tool.ruff" for r in json.load(open("engineering.json"))["findings"])'
python "$root/code_xray.py" scan demo --json -o expected.json
check_refusal() {
    local status=0
    "$@" scan demo --json -o expected.json 2>/dev/null || status=$?
    test "$status" = 1
    cmp original.json expected.json
}
cp expected.json original.json
check_refusal python "$root/code_xray.py"
for kind in direct rebuilt; do
    uv venv --python "$(command -v python)" "$kind/env"
    uv pip install --python "$kind/env/bin/python" --no-index --no-deps "$kind"/*.whl
    version=$("$kind/env/bin/python" -c 'from importlib.metadata import version; print(version("obversary-xray"))')
    test "$version" = "$(python "$root/code_xray.py" --version)"
    test "$version" = "$("$kind/env/bin/code-xray" --version)"
    if [[ ${GITHUB_REF_TYPE:-} == tag ]]; then
        test "$GITHUB_REF_NAME" = "v$version"
    fi
    "$kind/env/bin/code-xray" --help > /dev/null
    "$kind/env/bin/code-xray" menu --help > /dev/null
    status=0
    "$kind/env/bin/code-xray" menu < /dev/null > "$kind.menu" 2>/dev/null || status=$?
    test "$status" = 2
    test ! -s "$kind.menu"
    "$kind/env/bin/code-xray" map demo > "$kind.map"
    cmp expected.map "$kind.map"
    "$kind/env/bin/code-xray" map demo --group manifest --all > "$kind.group.map"
    cmp expected-group.map "$kind.group.map"
    "$kind/env/bin/code-xray" map demo --view folders --all > "$kind.folders.map"
    cmp expected-folders.map "$kind.folders.map"
    "$kind/env/bin/code-xray" map demo --view imports --all > "$kind.imports.map"
    cmp expected-imports.map "$kind.imports.map"
    "$kind/env/bin/code-xray" scan demo --json > "$kind.json"
    cmp expected.json "$kind.json"
    "$kind/env/bin/code-xray" inspect demo --json > "$kind.engineering.json"
    cmp engineering.json "$kind.engineering.json"
    check_refusal "$kind/env/bin/code-xray"
done
mkdir -p "$root/dist"
cp direct/*.whl direct/*.tar.gz "$root/dist/"
