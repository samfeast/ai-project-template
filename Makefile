# Checks and fixed actions for developing tooling

# Keep going after a failed target so `make check` reports every failure in one
# run, rather than exiting after the first failure
MAKEFLAGS += -k

# Runs a check, prints PASSED on success, and prints the failure otherwise
STEP := ./scripts/step

.PHONY: help check lint typecheck test format setup

# Help is generated from the `## description` on each target line
help:
	@echo "Checks and actions for tooling:"
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | \
		awk 'BEGIN {FS = ":.*## "}; {printf "  make %-20s %s\n", $$1, $$2}'
	@echo ""
	@echo "Add VERBOSE=1 to show each check's full output (e.g. make check VERBOSE=1)."
	@echo ""
	@echo "The tooling CLI itself:"
	@echo "  uv run ai-project-template --help"

# --- checks ------------------------------------------------------------------

check: lint typecheck test ## run every check, reporting all failures
	@:

lint: ## ruff lint + format check
	@$(STEP) lint 'uv run python -m ruff check . && uv run python -m ruff format --check .'

typecheck: ## ty
	@$(STEP) ty 'uv run python -m ty check'

test: ## pytest
	@$(STEP) pytest 'uv run pytest'

# --- actions -----------------------------------------------------------------

# --exit-zero so formatting still runs even if there are unfixable lint errors
format: ## ruff autofix + format
	uv run python -m ruff check --fix --exit-zero .
	uv run python -m ruff format .

# git doesn't copy this setting when a repository is cloned
setup: ## enable this repo's git hooks (once per clone)
	git config core.hooksPath .githooks
