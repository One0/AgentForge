.DEFAULT_GOAL := help
.PHONY: help check-env db-status db-start db-stop compose-validate secret-check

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

secret-check: ## Run gitleaks if installed locally
	@if command -v gitleaks >/dev/null 2>&1; then \
		gitleaks dir . --no-banner; \
	else \
		echo "SKIPPED: gitleaks not installed (install with: brew install gitleaks)"; \
	fi
