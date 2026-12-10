# AGENTS.md — context for agents working ON this template

> Note: this file is for agents helping *develop this template*, not the
> AGENTS.md that will eventually ship *inside* projects generated from it
> (that one is still to be written — see Open questions).

## What this project is

An AI-first Python project template whose core purpose is **architectural
static linting**. The central concept is the **module**: a component with a
distinct responsibility, a public interface, private internals, and its own
unit tests, living at `app/src/app/modules/<name>/`.

Two architectural properties will be enforced by static analysis (tooling not
yet chosen — see Open questions):

1. Modules may only import from the **public interface** of other modules,
   never their internals.
2. A **one-way dependency flow** between modules (e.g. layered
   architecture: presentation → domain, never the reverse).

Everything in this repo exists to serve those two properties: the module
layout, the codegen CLI, the lint config, and the documentation.

## Locked design decisions

These were decided deliberately. Do not revisit them without explicit
discussion; if one seems wrong, raise it rather than working around it.

### Module public interface: `api.py`, not `__init__.py`

- **A module's public interface is `api.py`. Nothing else in the module
  directory is importable from outside the module.**
- `__init__.py` (module level) carries **nothing but a fixed marker
  docstring** (emitted by the codegen templates) — by decree, so no
  accidental second surface can appear. No imports, no re-exports, no code.
  Keep it that way; don't "helpfully" add re-exports.
- Cross-module import rule: `from app.modules.<other>.api import <name>` is
  the only legal cross-module import form.
- Within your own module, everything is importable (internals included).
- A module's own tests may import its internals (unit tests exist to test
  internals, including failure paths of private functions).
- Adding a public API = write the function in `api.py`. One step, one file.
  There is deliberately no `__all__` / re-export bookkeeping: a single
  source of truth means no drift. `api.py` defines its public functions
  directly (they may delegate to internals); it never re-exports names
  imported from elsewhere.

### Types: one built-in shared-types module

- **Every type that crosses a module boundary is defined in the built-in
  types module** (a module under `app/modules/`, like any other; its name is
  still an open question). It has a fixed place in the dependency flow:
  - every other module may import it (through its `api.py`, as usual);
  - it imports no other module.
- Consequently a user-defined module's `api.py` **never declares types**:
  its signatures use built-in types or Python/stdlib types only.
- Types used only inside one module live in that module's
  `internal/types.py` and must never appear in its `api.py` signatures.

### Package layout

- **Every directory under any `src/` tree contains an `__init__.py`** — no
  namespace packages, no exceptions. All contain no code (the codegen emits a
  marker docstring in module-level and module `tests/` `__init__.py` files).
  This includes `app/modules/` and each module's `tests/` and `internal/`
  directories.
- `app/src/app/__init__.py` anchors the `app` package (needed by `uv_build`)
  and is empty like every other `__init__.py`. The `app` console script's
  entry point is `app/src/app/main.py` (`app.main:main`).

### Repo structure: two independent uv projects (no workspace)

`app` is the product; `tooling` is bespoke tooling that operates on it. They
share a repository but **not** an environment. A uv workspace was tried and
rejected: one shared venv lets app code import tooling's dependencies
(jinja2, grimp, `tooling` itself) undetected.

**Invariant: anything that RUNS app code lives in app's environment;
anything that only READS or WRITES app code lives in tooling's.**

- `app/` and `tooling/` each have their own `pyproject.toml`, `uv.lock`,
  `.venv`, and `.python-version`. There is no root `pyproject.toml`.
- **Neither project depends on the other.** Tooling treats the app as files
  on disk (paths, parsing); it must never import or install the `app`
  package, because that would drag app's runtime deps into tooling's env.
- **Tooling never assumes where the app is.** The app root (the directory
  holding the app's `pyproject.toml`) is always passed in via the required
  global `--app-root` option; there are no paths relative to tooling's own
  source. Everything inside the app is located via `AppLayout`
  (`tooling/src/tooling/app_layout.py`), the single place that knows the
  app's internal layout. This keeps the two projects separable into
  different repositories later.
- **Tooling never assumes the app's package name either.** `app` is only
  the default. `resolve_app_layout` derives the package name from the app's
  `pyproject.toml` exactly as `uv_build` does (`[tool.uv.build-backend]
  module-name`, else the normalised `[project] name`), and everything uses
  `AppLayout.package_name` / `package_path`. Never spell `"app"` as a package
  name in tooling code or templates (templates get `{{ PACKAGE_NAME }}`). The
  tooling test fixtures run under both `app` and `my_proj` to catch this.
- Where dependencies go:
  - runtime dep of app code → `uv add --project app <dep>`
  - tool that *runs* app code (pytest) → `uv add --project app --dev <dep>`
  - tool that *reads/writes* app code (ruff, ty, jinja2, future grimp) →
    `uv add --project tooling <dep>` (runtime deps of tooling, since the
    tooling CLI drives them)
  - dev dep for testing tooling itself → `uv add --project tooling --dev <dep>`
- **Shared config lives at the repo root**: `ruff.toml` and `ty.toml`. Ruff
  finds `ruff.toml` by walking up from each file. ty is always given
  `--config-file ty.toml` explicitly. Never add `[tool.ruff]` or `[tool.ty]`
  to a member pyproject (it would shadow the root config).
- ty checks each project in a **separate run** with `--project <dir>
  --python <dir>/.venv`. The project dir must be the root (not the repo root)
  or ty resolves the sibling project's directory as a namespace package and
  the isolation is lost.
- `.python-version` must be per project: `uv ... --project X` reads it from
  X's directory, not the repo root.

### Two front doors: Makefile vs tooling CLI

The two are split by kind of task, so they never wrap each other:

- **`Makefile`: checks and other fixed actions.** One-shot, argument-free
  pipelines: run, get a result. It holds **no logic and takes no arguments**;
  each target is a single tool invocation in the right env.
  - Each check is its own target and `MAKEFLAGS += -k` is set, so
    `make check` runs every check and reports all failures in one run
    (exiting non-zero if any failed). Never put two checks in one recipe:
    make stops a recipe at its first failing line.
- **Tooling CLI: working with the project source.** Codegen today; later
  dependency-graph building/analysis, etc. Anything with subcommands,
  arguments or options goes here (argparse, testable Python).
  - Don't add Make targets that wrap CLI commands (e.g. no `make module
    NAME=...`); that's a second CLI that drifts.
  - A *check* that needs code (e.g. the future architecture linter) is
    implemented as a tooling CLI command and called from Make as one more
    check target, exactly like ruff or ty. That's orchestration, not
    duplication.

## Commands

Run everything from the repo root. Never cd into a project.

Checks and fixed actions (read the `Makefile` for the underlying commands):

```bash
make check                # lint + typecheck + test, all failures reported (run before finishing work)
make lint                 # ruff check + format check, whole repo
make typecheck            # ty on app and tooling, each against its own venv
make test                 # pytest in app env, then in tooling env
make format               # ruff autofix + format, whole repo
make sync                 # sync both venvs (first-time setup / after dep edits)
make run                  # run the app (no-op stub for now)
```

Working with the source (tooling CLI):

```bash
uv run --project tooling tooling --help
uv run --project tooling tooling --app-root app create-module --name <name>   # scaffold a module
uv run --project tooling tooling --app-root app rename-package --name <name>  # one-off: rename the `app` package
```

`--app-root` is a global option, so it goes **before** the subcommand. Make
targets that call the tooling CLI (e.g. future checks) pass `--app-root app`.

Module names must be lowercase snake_case (`^[a-z][a-z0-9]*(_[a-z0-9]+)*$`,
not a Python keyword). `create-module` never overwrites an existing file.

`rename-package` renames the app's import package (the default is `app`):
it moves `src/<old>/` and updates the package name and console-script
targets in the app's `pyproject.toml`. The console script stays named `app`,
so `uv run app` and the Makefile never change; `uv.lock` refreshes on the
next `uv run`. It's a one-off for fresh projects: it refuses once any code
imports the package by name, since those imports would need rewriting.

`uv run --project X ...` syncs X's env automatically, so `make sync` is
rarely needed explicitly.

## Open questions

- **Static-analysis tooling** for the two architectural properties
  (import-linter, grimp directly, or a bespoke linter).
- **Name of the built-in types module.**
- **The AGENTS.md shipped inside generated projects** — not yet written.
- **How projects are generated and updated from the template** (GitHub
  template repo, copier, or tooling distributed as a versioned package).