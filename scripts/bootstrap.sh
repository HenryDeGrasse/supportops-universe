#!/usr/bin/env bash
set -euo pipefail

uv sync
pnpm install
uv run playwright install chromium
if [[ ! -f .env && -f .env.example ]]; then
  cp .env.example .env
  echo "Created .env from .env.example. Fill OPENAI_API_KEY, SUPPORTOPS_OPENAI_API_KEY, or OPENROUTER_API_KEY before keyed browser runs."
fi
uv run supportops seed --seed 42
uv run supportops doctor
