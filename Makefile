.DEFAULT_GOAL := help
.PHONY: help check-env db-status db-start db-stop compose-validate secret-check secret-check-dir api-sync api-dev api-lint api-format api-typecheck api-test api-check db-current db-migrate db-downgrade db-revision compose-up compose-down compose-status web-install web-dev web-lint web-typecheck web-test web-build web-check api-test-mysql docs-check release-check auth-bootstrap compose-prod-validate

help: ## Show available targets
	@awk 'BEGIN {FS = ":.*## "} /^[a-zA-Z0-9_-]+:.*## / {printf "  %-18s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

check-env: ## Verify local developer toolchain (read-only)
	@echo "Git:    $$(git --version)"
	@echo "gh:     $$(gh --version | head -n 1)"
	@echo "uv:     $$(uv --version)"
	@echo "Node:   $$(node --version)"
	@echo "pnpm:   $$(pnpm --version)"
	@echo "MySQL:  $$(mysql --version)"
	@echo "Docker: $$(docker --version)"

db-status: ## Check native Homebrew MySQL service status
	@brew services list | grep -E "Name|mysql" || true

db-start: ## Start native Homebrew mysql@8.4 service
	@brew services start mysql@8.4

db-stop: ## Stop native Homebrew mysql@8.4 service
	@brew services stop mysql@8.4

compose-validate: ## Validate optional Docker Compose file syntax
	@docker compose --env-file .env.example config --quiet && echo "PASS: compose.yaml valid"

secret-check: ## Scan git history and commits for secrets with gitleaks (redacted)
	@if command -v gitleaks >/dev/null 2>&1; then \
		gitleaks git . --no-banner --redact; \
	else \
		echo "SKIPPED: gitleaks not installed (install with: brew install gitleaks)"; \
	fi

secret-check-dir: ## Scan full working directory including gitignored files (redacted)
	@if command -v gitleaks >/dev/null 2>&1; then \
		gitleaks dir . --no-banner --redact; \
	else \
		echo "SKIPPED: gitleaks not installed (install with: brew install gitleaks)"; \
	fi

api-sync: ## Install backend dependencies from uv.lock
	@cd apps/api && uv sync --dev

api-dev: ## Run FastAPI dev server locally on 127.0.0.1:8000
	@cd apps/api && uv run uvicorn agentforge_api.main:app --reload --host 127.0.0.1 --port 8000

api-lint: ## Run Ruff lint and format checks
	@cd apps/api && uv run ruff check . && uv run ruff format --check .

api-format: ## Format backend Python code with Ruff
	@cd apps/api && uv run ruff format .

api-typecheck: ## Run strict mypy type checks
	@cd apps/api && uv run mypy src tests

api-test: ## Run backend pytest suite with coverage gate
	@cd apps/api && uv run pytest

api-check: api-lint api-typecheck api-test ## Run full local backend quality gate

db-current: ## Show current Alembic migration revision
	@cd apps/api && uv run alembic current

db-migrate: ## Apply all pending Alembic migrations (alembic upgrade head)
	@cd apps/api && uv run alembic upgrade head

db-downgrade: ## Roll back the latest Alembic migration (alembic downgrade -1)
	@cd apps/api && uv run alembic downgrade -1

db-revision: ## Generate a new empty Alembic revision (usage: make db-revision MSG="...")
	@test -n "$(MSG)" || (echo "Set MSG, e.g. make db-revision MSG=add_agents_table" && exit 1)
	@cd apps/api && uv run alembic revision -m "$(MSG)"

compose-up: ## Start optional Docker MySQL 8.4 container (reads .env)
	@docker compose up -d mysql

compose-down: ## Stop optional Docker MySQL 8.4 container (keeps volume)
	@docker compose stop mysql

compose-status: ## Show Docker Compose MySQL container status
	@docker compose ps mysql

web-install: ## Install frontend workspace dependencies from pnpm-lock.yaml
	@pnpm install

web-dev: ## Run Next.js dev server locally on 127.0.0.1:3000
	@pnpm --filter @agentforge/web dev

web-lint: ## Run ESLint across apps/web
	@pnpm --filter @agentforge/web lint

web-typecheck: ## Run Next.js typegen and strict TypeScript checks
	@pnpm --filter @agentforge/web typecheck

web-test: ## Run frontend Vitest unit and component tests
	@pnpm --filter @agentforge/web test

web-build: ## Run production Next.js build for apps/web
	@NEXT_TELEMETRY_DISABLED=1 pnpm --filter @agentforge/web build

web-check: web-lint web-typecheck web-test web-build ## Run full local frontend quality gate

api-test-mysql: ## Run MySQL 8.4 repository integration tests against live DB
	@cd apps/api && uv run pytest -m mysql_integration -o addopts="-q --strict-markers" --cov=agentforge_api.modules.agents.repository --cov=agentforge_api.modules.workflows.repository --cov=agentforge_api.modules.audit.repository --cov=agentforge_api.modules.providers.usage_repository --cov=agentforge_api.modules.auth.repository --cov=agentforge_api.modules.teams.repository --cov=agentforge_api.modules.security.repository --cov-branch --cov-report=term-missing --cov-fail-under=75

docs-check: ## Validate Markdown links, README assets, and placeholder markers
	@python3 scripts/verify_release.py --docs-only

release-check: ## Run release readiness checks (excludes live MySQL integration)
	@python3 scripts/verify_release.py
	@cd apps/api && uv lock --check
	@pnpm peers check
	@pnpm audit --prod
	@$(MAKE) api-check
	@$(MAKE) web-check
	@$(MAKE) secret-check
	@echo "PASS: release-check complete (run 'make api-test-mysql' against live MySQL 8.4)"

auth-bootstrap: ## Bootstrap initial admin account interactively (no argv secrets)
	@cd apps/api && uv run python -m agentforge_api.modules.auth.cli bootstrap-admin

compose-prod-validate: ## Validate compose.prod.yaml, port isolation, and backup script syntax
	@docker compose --env-file deploy/vps/.env.prod.example -f compose.prod.yaml config --quiet
	@docker compose --env-file deploy/vps/.env.prod.example -f compose.prod.yaml config --format json | python3 -c 'import json, sys; cfg = json.load(sys.stdin); svcs = cfg.get("services", {}); bad = {k: v.get("ports") for k, v in svcs.items() if k != "caddy" and v.get("ports")}; assert not bad, f"Exposed non-proxy ports: {bad}"; cp = sorted((int(p["published"]), p.get("protocol", "tcp")) for p in svcs.get("caddy", {}).get("ports", [])); assert cp == [(80, "tcp"), (443, "tcp"), (443, "udp")], f"Unexpected caddy ports: {cp}"; print("PASS: compose.prod.yaml valid and port-isolated (caddy only: 80/tcp, 443/tcp, 443/udp)")'
	@bash -n scripts/backup_mysql.sh scripts/restore_mysql.sh && echo "PASS: backup/restore scripts syntax valid"
