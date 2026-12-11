# Checks and fixed actions for this project. Run `make` to list them.
#
# This file holds no logic and takes no arguments: each target is a single
# tool invocation in the right environment. Anything with subcommands,
# arguments or options is the tooling CLI's job.

# NOTE: anything that RUNS this project's code runs in its own venv (.venv);
# anything that only READS/WRITES it (ruff, ty, codegen) runs in tooling's.

# Keep going after a failed target so `make check` reports every failure in
# one run, rather than exiting after the first failure
MAKEFLAGS += -k

# Runs a command in tooling's environment. For now tooling must sit next to
# this project (as in the template repo); this will become a pinned release
# of tooling once it is published.
TOOLING := uv run --project ../tooling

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
	@echo "Checks and actions for this project:"
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | \
		awk 'BEGIN {FS = ":.*## "}; {printf "  make %-20s %s\n", $$1, $$2}'
	@echo ""
	@echo "Working with the source (e.g. creating modules) is the tooling CLI's job:"
	@echo "  $(TOOLING) tooling --project-root . --help"

# --- checks ------------------------------------------------------------------

check: lint typecheck test ## run every check, reporting all failures
	@:

lint: ruff-check ruff-format-check ## ruff lint + format check
	@:

ruff-check: ## ruff lint only
	$(call step,ruff lint,$(TOOLING) ruff check .)

ruff-format-check: ## ruff format check only
	$(call step,ruff format check,$(TOOLING) ruff format --check .)

# ty runs from tooling's venv but reads this project's, so that must be synced
# first
typecheck: sync ## ty, against this project's venv
	$(call step,ty,$(TOOLING) ty check --python .venv)

# pytest exits 5 when no tests are collected - treat that as success
test: ## pytest, in this project's venv
	$(call step,pytest,uv run pytest || [ $$? -eq 5 ])

# --- actions -----------------------------------------------------------------

# --exit-zero so formatting still runs when lint errors remain that can't be
# fixed automatically (ruff still prints them; `make check` still fails)
format: ## ruff autofix + format
	$(TOOLING) ruff check --fix --exit-zero .
	$(TOOLING) ruff format .

sync: ## sync this project's venv
	@uv sync --quiet

run: ## run this project's `app` console script
	uv run app
