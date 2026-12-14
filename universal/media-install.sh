#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
case "${1:-}" in
    inspect|verify-kit) exec ./quickintosh-install "$1" ;;
esac
./quickintosh-install inspect
if (( EUID == 0 )); then
    exec ./quickintosh-install install "$@"
elif command -v sudo >/dev/null; then
    exec sudo -- "$PWD/quickintosh-install" install "$@"
else
    exec pkexec "$PWD/quickintosh-install" install "$@"
fi
