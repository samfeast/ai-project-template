# Argument-free checks and actions, each run against one project
#
# The project is part of the target name: `make check-example` runs every
# check on example/, and `make check-tooling` on the tooling itself. This file
# should hold no other logic and take no arguments. Anything that needs more
# complex behaviour should live in the tooling CLI.

# NOTE: anything that RUNS a project's code runs in that project's venv
# (<project>/.venv); anything that only READS/WRITES it runs in tooling's venv.

# NOTE: no target prefix may be a prefix of another (e.g. `lint-%` alongside
# `lint-ruff-%`). GNU make 3.81, which macOS ships, picks the first matching
# pattern rule rather than the most specific one.

# Keep going after a failed target so `make check-<project>` reports every
# failure in one run, rather than exiting after the first failure
MAKEFLAGS += -k

TOOLING := uv run --project tooling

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
.PHONY: help

# Help is generated from the `## description` on each target line
help:
	@echo "Checks and actions, where <project> is a project directory (e.g. example)"
	@echo "or tooling:"
	@grep -E '^[a-z%-]+:.*## ' $(MAKEFILE_LIST) | \
		awk 'BEGIN {FS = ":.*## "}; {sub(/%/, "<project>", $$1); printf "  make %-34s %s\n", $$1, $$2}'
	@echo ""
	@echo "Working with the source (creating projects and modules) is the tooling CLI's job:"
	@echo "  uv run --project tooling tooling --project-root <project> --help"

# --- checks ------------------------------------------------------------------

check-%: lint-% typecheck-% test-% ## run every check, reporting all failures
	@:

lint-%: ruff-check-% ruff-format-check-% ## ruff lint + format check
	@:

ruff-check-%: ## ruff lint only
	$(call step,ruff lint ($*),$(TOOLING) ruff check $*)

ruff-format-check-%: ## ruff format check only
	$(call step,ruff format check ($*),$(TOOLING) ruff format --check $*)

# ty reads the project's venv but runs from tooling's, so the project's venv
# must be synced first
typecheck-%: sync-% ## ty, against the project's own venv
	$(call step,ty ($*),$(TY) --project $* --python $*/.venv)

# pytest exits 5 when no tests are collected - treat that as success
test-%: ## pytest, in the project's own venv
	$(call step,pytest ($*),uv run --project $* pytest $* || [ $$? -eq 5 ])

# --- actions -----------------------------------------------------------------

# --exit-zero so formatting still runs when lint errors remain that can't be
# fixed automatically (ruff still prints them; check-<project> still fails)
format-%: ## ruff autofix + format
	$(TOOLING) ruff check --fix --exit-zero $*
	$(TOOLING) ruff format $*

sync-%: ## sync the project's venv
	@uv sync --project $* --quiet

run-%: ## run the project's `app` console script
	uv run --project $* app
