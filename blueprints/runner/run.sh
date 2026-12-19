#!/bin/bash
set -eu

name=${1:?blueprint name or all}
shift || true
if [[ "${1:-}" == "local" ]]; then shift; fi
input=${1:-}
if [[ -n "$input" && "$input" != /* ]]; then input="$PWD/$input"; fi
cd "$(dirname "$0")"
exec python3 -B cli.py "$name" "$input"
