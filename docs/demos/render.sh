#!/usr/bin/env bash
# Render synthetic XRAY demos from the repository root with documentation tools.
set -euo pipefail

xray_repo=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd -P)
for tool in vhs ttyd ffmpeg python3 sed fold; do
    command -v "$tool" >/dev/null || { printf 'Missing documentation tool: %s\n' "$tool" >&2; exit 1; }
done
xray_vhs_dir=$(mktemp -d /tmp/xray-vhs.XXXXXX)
trap 'rm -rf -- "$xray_vhs_dir"' EXIT
mkdir -p "$xray_vhs_dir/home" "$xray_vhs_dir/demo/src" "$xray_vhs_dir/demo/tests"
printf 'import os\nfrom .storage import load\n' > "$xray_vhs_dir/demo/src/main.py"
printf 'def load():\n    return "sample"\n' > "$xray_vhs_dir/demo/src/storage.py"
printf 'def test_example():\n    assert True\n' > "$xray_vhs_dir/demo/tests/test_sample.py"
printf '[project]\nname = "sample-project"\nversion = "1.0"\n\n[tool.ruff]\n' > "$xray_vhs_dir/demo/pyproject.toml"

# A private, temporary home avoids recording a user's shell configuration or prompt.
export HOME="$xray_vhs_dir/home" XDG_CONFIG_HOME="$xray_vhs_dir/home/.config"
export XRAY_VHS_ROOT="$xray_vhs_dir" XRAY_VHS_CLI="$xray_repo/code_xray.py"
export SHELL=/bin/bash LC_ALL=C.UTF-8 TZ=UTC
unset PROMPT_COMMAND ENV BASH_ENV VHS_PUBLISH VHS_RECORD VHS_NO_SANDBOX
cd "$xray_repo"
mkdir -p docs/assets/demos
if (($#)); then
    xray_tapes=("$@")
else
    xray_tapes=(map folders imports inspect)
fi
for tape in "${xray_tapes[@]}"; do
    case "$tape" in map|folders|imports|inspect) ;; *) printf 'Unknown demo: %s\n' "$tape" >&2; exit 1 ;; esac
    vhs "docs/demos/$tape.tape"
done
