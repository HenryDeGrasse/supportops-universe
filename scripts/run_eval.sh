#!/usr/bin/env bash
set -euo pipefail
uv run supportops run-suite --suite "${2:-support_v0}" --agent "${1:-null}"
