# Argument-free checks and actions over the project

# This file should hold no logic and take no arguments. Anything that needs 
# more complex behaviour should live in the tooling CLI.

# NOTE: anything that RUNS app code lives in app's venv (app/.venv);
# anything that only READS/WRITES app code lives in tooling's venv (tooling/.venv).

# Keep going after a failed target so `make check` reports every failure in
# one run, rather than exiting after the first failure
MAKEFLAGS += -k

TOOLING := uv run --project tooling
APP     := uv run --project app

TY = $(TOOLING) ty check --config-file ty.toml

# On success only print "PASSED <label>", on failure print the captured output
# with "FAILED <label>". PASSED/FAILED are coloured only when stdout is a
# terminal and NO_COLOR is unset, so agents and CI logs get plain text.
define step
@out=$$( { $(2); } 2>&1 ); status=$$?; \
if [ -t 1 ] && [ -z "$${NO_COLOR:-}" ]; then g='\033[32m'; r='\033[31m'; n='\033[0m'; \
else g=''; r=''; n=''; fi; \
if [ $$status -eq 0 ]; then printf "$${g}PASSED$${n} %s\n" '$(1)'; \
else printf '%s\n' "$$out"; printf "$${r}FAILED$${n} %s\n" '$(1)'; exit $$status; fi
endef

.DEFAULT_GOAL := help
.PHONY: help sync sync-app sync-tooling format run check \
	lint lint-ruff lint-format \
	typecheck typecheck-app typecheck-tooling \
	test test-app test-tooling

# Help is generated from the `## description` on each target line
help:
	@echo "Checks and actions:"
	@grep -E '^[a-zA-Z_-]+:.*## ' $(MAKEFILE_LIST) | \
		awk 'BEGIN {FS = ":.*## "}; {printf "  make %-19s %s\n", $$1, $$2}'
	@echo ""
	@echo "Working with the source (codegen etc.) is the tooling CLI's job:"
	@echo "  uv run --project tooling tooling --app-root app --help"

# --- checks ------------------------------------------------------------------

check: lint typecheck test ## run every check, reporting all failures

lint: lint-ruff lint-format ## ruff lint + format check (whole repo)

lint-ruff: ## ruff lint only
	$(call step,ruff lint,$(TOOLING) ruff check .)

lint-format: ## ruff format check only
	$(call step,ruff format check,$(TOOLING) ruff format --check .)

typecheck: typecheck-app typecheck-tooling ## ty on app and tooling, each against its own venv

# ty reads app's venv but runs from tooling's, so app's venv must be synced first
typecheck-app: sync-app ## ty on app only
	$(call step,ty (app),$(TY) --project app --python app/.venv)

typecheck-tooling: ## ty on tooling only
	$(call step,ty (tooling),$(TY) --project tooling --python tooling/.venv)

test: test-app test-tooling ## pytest in app env, then tooling env

# pytest exits 5 when no tests are collected - treat that as success
test-app: ## pytest in app env only
	$(call step,pytest (app),$(APP) pytest app || [ $$? -eq 5 ])

test-tooling: ## pytest in tooling env only
	$(call step,pytest (tooling),$(TOOLING) pytest tooling || [ $$? -eq 5 ])

# --- actions -----------------------------------------------------------------

sync: sync-app sync-tooling ## sync both venvs (app/.venv, tooling/.venv)

sync-app: ## sync app's venv only
	@uv sync --project app --quiet

sync-tooling: ## sync tooling's venv only
	@uv sync --project tooling --quiet

format: ## ruff autofix + format (whole repo)
	$(TOOLING) ruff check --fix .
	$(TOOLING) ruff format .

run: ## run the app
	$(APP) app
