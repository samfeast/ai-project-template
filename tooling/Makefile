# Checks and fixed actions for developing tooling itself. Run `make` to list them.
#
# This file holds no logic and takes no arguments: each target is a single
# tool invocation in the right environment. Anything with subcommands,
# arguments or options is the tooling CLI's job.

# Keep going after a failed target so `make check` reports every failure in
# one run, rather than exiting after the first failure
MAKEFLAGS += -k

# Tools (ruff, ty) are dependencies of tooling, so they run in its own env
TOOLING := uv run

PROJECT := $(notdir $(CURDIR))

# On success only print "PASSED <label>", on failure print the captured output
# with "FAILED <label>". PASSED/FAILED are coloured only when stdout is a
# terminal and NO_COLOR is unset, so agents and CI logs get plain text.
define step
@out=$$( { $(2); } 2>&1 ); status=$$?; \
if [ -t 1 ] && [ -z "$${NO_COLOR:-}" ]; then g='\033[32m'; r='\033[31m'; n='\033[0m'; \
else g=''; r=''; n=''; fi; \
if [ $$status -eq 0 ]; then printf "$${g}PASSED$${n} %s\n" '$(1) ($(PROJECT))'; \
else printf '%s\n' "$$out"; printf "$${r}FAILED$${n} %s\n" '$(1) ($(PROJECT))'; exit $$status; fi
endef

.DEFAULT_GOAL := help
.PHONY: help check lint ruff-check ruff-format-check typecheck test format sync run

# Help is generated from the `## description` on each target line
help:
	@echo "Checks and actions for tooling:"
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | \
		awk 'BEGIN {FS = ":.*## "}; {printf "  make %-20s %s\n", $$1, $$2}'
	@echo ""
	@echo "The tooling CLI itself:"
	@echo "  uv run ai-project-template --help"

# --- checks ------------------------------------------------------------------

check: lint typecheck test ## run every check, reporting all failures
	@:

lint: ruff-check ruff-format-check ## ruff lint + format check
	@:

ruff-check: ## ruff lint only
	$(call step,ruff lint,$(TOOLING) python -m ruff check .)

ruff-format-check: ## ruff format check only
	$(call step,ruff format check,$(TOOLING) python -m ruff format --check .)

# ty reads the venv, so it must be synced first
typecheck: sync ## ty, against tooling's venv
	$(call step,ty,$(TOOLING) python -m ty check --python .venv)

# pytest exits 5 when no tests are collected - treat that as success
test: ## pytest, in tooling's venv
	$(call step,pytest,uv run pytest || [ $$? -eq 5 ])

# --- actions -----------------------------------------------------------------

# --exit-zero so formatting still runs when lint errors remain that can't be
# fixed automatically (ruff still prints them; `make check` still fails)
format: ## ruff autofix + format
	$(TOOLING) python -m ruff check --fix --exit-zero .
	$(TOOLING) python -m ruff format .

sync: ## sync tooling's venv
	@uv sync --quiet

run: ## run the tooling CLI (shows its help)
	uv run ai-project-template --help
