#!/bin/bash
set -eu
here=$(cd "$(dirname "$0")" && pwd)
exec bash "$here/../runner/run.sh" healthcare-prior-auth "$@"
