#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

KEEP_DOCKER_STACK="${KEEP_DOCKER_STACK:-0}"

is_up() {
  curl -fsS "$1" >/dev/null 2>&1
}

wait_for() {
  local url="$1"
  local label="$2"
  for _ in $(seq 1 90); do
    if is_up "$url"; then
      echo "PASS $label"
      return 0
    fi
    sleep 2
  done
  echo "Timed out waiting for $label at $url" >&2
  docker compose logs --tail=80 >&2 || true
  return 1
}

assert_host_ports_available() {
  if docker compose ps --services --filter status=running 2>/dev/null | grep -Eq '^(api|web)$'; then
    return 0
  fi

  uv run python - <<'PY'
import socket

ports = [8000, 5173]
occupied = []
for port in ports:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.25)
        if sock.connect_ex(("127.0.0.1", port)) == 0:
            occupied.append(port)

if occupied:
    formatted = ", ".join(str(port) for port in occupied)
    raise SystemExit(
        f"Host port(s) already in use: {formatted}. "
        "Stop local API/web dev servers or run docker compose down, then rerun scripts/run_docker_smoke.sh."
    )
PY
}

cleanup() {
  if [[ "$KEEP_DOCKER_STACK" != "1" ]]; then
    docker compose down
  fi
}
trap cleanup EXIT

uv run supportops acceptance-status --strict-docker
docker compose config >/dev/null
assert_host_ports_available
docker compose up -d

wait_for "http://127.0.0.1:8000/api/health" "docker_api_health"
wait_for "http://127.0.0.1:5173" "docker_web_health"

uv run python - <<'PY'
import json
import urllib.request

with urllib.request.urlopen("http://127.0.0.1:8000/api/customers", timeout=5) as response:
    customers = json.load(response)
if len(customers) < 20:
    raise SystemExit(f"Expected at least 20 seeded customers, found {len(customers)}")
print("PASS docker_seeded_customers")

with urllib.request.urlopen("http://127.0.0.1:5173/customers", timeout=5) as response:
    html = response.read().decode("utf-8", errors="replace")
if '<div id="root">' not in html:
    raise SystemExit("Expected Vite app shell in /customers response")
print("PASS docker_web_shell")
PY

docker compose ps
echo "Docker smoke complete."
