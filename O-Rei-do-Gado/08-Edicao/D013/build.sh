#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd -- "$(dirname -- "$0")" && pwd)"
if [ "$#" -lt 4 ]; then printf '%s\n' 'Uso: build.sh SAÍDA AAAA-MM-DD SHA_GIT NARRATIVA.md [CONSULTA.md...] REFERENCIAS.md' >&2; exit 2; fi
export LC_ALL=C.UTF-8 TZ=UTC
python "$HERE/build.py" "$@"
