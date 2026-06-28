seed:
	uv run supportops seed --seed 42

check:
	scripts/check.sh

migrate:
	uv run alembic upgrade head

dev:
	scripts/dev.sh

api:
	uv run supportops dev

web:
	pnpm --filter @supportops/web dev

test:
	uv run pytest

run-null:
	uv run supportops run-one --task refund_easy_001 --agent null

run-oracle:
	uv run supportops run-one --task refund_easy_001 --agent oracle

run-v0-oracle:
	uv run supportops run-suite --suite support_v0 --agent oracle-tool

status:
	uv run supportops acceptance-status --include-docker

env-check:
	uv run supportops acceptance-status --strict-env

keyed-check:
	scripts/keyed_check.sh

browser-smoke task="refund_easy_001":
	scripts/final_acceptance.sh smoke {{task}}

browser-suite suite="support_v0":
	scripts/final_acceptance.sh suite {{suite}}

acceptance suite="support_v0":
	scripts/final_acceptance.sh all {{suite}}

acceptance-docker suite="support_v0":
	SUPPORTOPS_REQUIRE_DOCKER=1 scripts/final_acceptance.sh all {{suite}}

docker-smoke:
	scripts/run_docker_smoke.sh

demo task="refund_easy_001":
	scripts/prepare_demo.sh {{task}}
