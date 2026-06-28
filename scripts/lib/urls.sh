#!/usr/bin/env bash

load_supportops_urls() {
  eval "$(
    uv run python - <<'PY'
from urllib.parse import urlparse
from supportops.config import settings


def shell_quote(value: object) -> str:
    return "'" + str(value).replace("'", "'\"'\"'") + "'"


def parts(url: str, default_port: int) -> tuple[str, int]:
    parsed = urlparse(url)
    host = parsed.hostname or "127.0.0.1"
    port = parsed.port or default_port
    return host, port


api_host, api_port = parts(settings.api_base, 8000)
web_host, web_port = parts(settings.web_base, 5173)
values = {
    "SUPPORTOPS_SCRIPT_API_BASE": settings.api_base.rstrip("/"),
    "SUPPORTOPS_SCRIPT_WEB_BASE": settings.web_base.rstrip("/"),
    "SUPPORTOPS_SCRIPT_API_HOST": api_host,
    "SUPPORTOPS_SCRIPT_API_PORT": api_port,
    "SUPPORTOPS_SCRIPT_WEB_HOST": web_host,
    "SUPPORTOPS_SCRIPT_WEB_PORT": web_port,
}
for key, value in values.items():
    print(f"export {key}={shell_quote(value)}")
PY
  )"
  export VITE_PROXY_API_TARGET="${VITE_PROXY_API_TARGET:-$SUPPORTOPS_SCRIPT_API_BASE}"
}
