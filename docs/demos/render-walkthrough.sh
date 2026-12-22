#!/usr/bin/env bash
# Record public repository and RPM observations without running target code.
set -euo pipefail
repo=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd -P)
for tool in vhs ttyd ffmpeg python3 git curl rpm sha256sum fold; do
    command -v "$tool" >/dev/null || { printf 'Missing tool: %s\n' "$tool" >&2; exit 1; }
done
work=$(mktemp -d /tmp/xray-walkthrough.XXXXXX)
trap 'rm -rf -- "$work"' EXIT
curl -fsSL -o "$work/hello.rpm" 'https://kojipkgs.fedoraproject.org/packages/hello/2.12.3/1.fc43/x86_64/hello-2.12.3-1.fc43.x86_64.rpm'
printf '%s  %s\n' 'a6614013637707e339e054731ba917b1b352cba2045526a6fb050c58589ed4b6' "$work/hello.rpm" | sha256sum -c -
export XRAY_WALKTHROUGH_DIR="$work" GIT_TERMINAL_PROMPT=0 GIT_LFS_SKIP_SMUDGE=1
export GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null XDG_CONFIG_HOME="$work/config"
export SHELL=/bin/bash LC_ALL=C.UTF-8 TZ=UTC
unset PROMPT_COMMAND ENV BASH_ENV VHS_PUBLISH VHS_RECORD VHS_NO_SANDBOX
cd "$repo"
vhs docs/demos/robinshood.tape
