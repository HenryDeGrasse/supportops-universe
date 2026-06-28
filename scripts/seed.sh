#!/usr/bin/env bash
set -euo pipefail
uv run supportops seed --seed "${1:-42}"
