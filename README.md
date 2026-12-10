# AI-first Python project template

A Python project template for AI-assisted development, where good structure
is **enforced by tooling, not left to convention**. Coding agents copy whatever
patterns they find in a codebase, so this template makes the architecture
explicit and checkable, so that breaking it fails a check.

The central concept is the **module**: a component with a distinct
responsibility, a public interface (`api.py`), private internals and its own
unit tests. The template ships with:

- a fixed project layout built around modules;
- a **tooling CLI** that generates and changes code (e.g. scaffolds modules), so
  new code starts in the right shape;
- a **Makefile** of argument-free checks (lint, type check, test) that agents and
  CI run to verify their work.

Static analysis for the two architectural rules (modules only import each
other's `api.py`; dependencies flow one way between modules) is planned but not
yet implemented. Until then those rules are documented in `AGENTS.md`.

> **Status:** early. Module creation and package renaming work today; the
> architectural linters are still to come.

## Prerequisites

- [uv](https://docs.astral.sh/uv/) (installs Python 3.14 for you as needed)
- `make`

## Repository layout

```
.
├── app/                      # the product: an independent uv project
│   ├── pyproject.toml
│   └── src/app/              # the app's package ("app" by default; renameable)
│       ├── main.py           # entry point of the `app` console script
│       └── modules/
│           └── <module>/
│               ├── __init__.py   # marker only, never edited
│               ├── api.py        # the module's public interface
│               ├── internal/     # private implementation (add it when needed)
│               └── tests/        # the module's unit tests
├── tooling/                  # bespoke tooling that reads/writes app: a separate uv project
├── Makefile                  # checks and fixed actions
├── ruff.toml, ty.toml        # lint and type-check config shared by both projects
└── AGENTS.md                 # context for agents developing this template
```

---

## 1. Contributing to, extending or forking the template

### How the repo is organised

**Two independent uv projects, no workspace.** `app/` and `tooling/` each have
their own `pyproject.toml`, `uv.lock`, `.venv` and `.python-version`, and
neither depends on the other. The rule that decides where something goes:

> Anything that **runs** app code lives in app's environment; anything that
> only **reads or writes** app code lives in tooling's.

So pytest for the app is an app dev dependency, while ruff, ty and jinja2 are
tooling dependencies. Tooling treats the app as files on disk: it never imports
or installs the `app` package. It doesn't assume where the app is, either; the
app root is always passed with `--app-root`. It doesn't hardcode the package
name: it reads the name from the app's `pyproject.toml`, the same way the build
backend does.

| Adding... | Command |
|---|---|
| a runtime dependency of the app | `uv add --project app <dep>` |
| a tool that runs app code (e.g. pytest plugins) | `uv add --project app --dev <dep>` |
| a tool that reads/writes app code (linters, codegen) | `uv add --project tooling <dep>` |
| a dev dependency for testing tooling itself | `uv add --project tooling --dev <dep>` |

### Makefile vs tooling CLI

The two front doors are split by kind of task, and never wrap each other:

- **Makefile: checks and other fixed actions.** One-shot, argument-free,
  logic-free targets; each is a single tool invocation in the right
  environment. `MAKEFLAGS += -k` means `make check` runs every check and
  reports all failures in one go. Keep one check per target: make stops a
  recipe at its first failing line.
- **Tooling CLI: working with the project source.** Anything with
  subcommands, arguments or options (codegen today; dependency-graph analysis
  later). It's argparse plus ordinary, testable Python.

A check that needs real code (such as the future architecture linter) is
written as a tooling CLI command, then called from a Make target like any other
check. Don't add Make targets that wrap CLI commands for convenience (e.g.
`make module NAME=...`): that's a second CLI that drifts out of sync with the
real one.

### Key commands

```bash
make check                              # everything: lint, typecheck, test (app + tooling)
make format                             # ruff autofix + format
make test-tooling                       # just tooling's tests
uv run --project tooling tooling --app-root app --help
```

### Extending

- **A new CLI command:** add `tooling/src/tooling/cli/<name>_command.py` with a
  `register(subparsers)` function (see `create_module_command.py`), and register
  it in `cli/main.py`. Commands receive a validated `AppLayout` and return a
  `Result`; returned `Error`s are reported by the CLI without a traceback.
- **A new check:** add a Make target using the `step` macro, and add it to the
  relevant aggregate target (`lint`, `typecheck`, `test` or `check`).
- **A new file in generated modules:** add a Jinja template under
  `tooling/src/tooling/codegen/templates/` and an entry in `MODULE_SCRIPTS`
  (`codegen/module_structure.py`). Every template receives `PACKAGE_NAME` and
  `MODULE_NAME`, plus any variables set on its `ModuleScript`.
- **Locating anything in the app:** go through `AppLayout`
  (`tooling/src/tooling/app_layout.py`), the single place that knows the app's
  layout. Never spell the package name `app` in tooling code or templates;
  tooling's test fixtures run under both `app` and `my_proj` to catch it.

Shared config lives at the repo root (`ruff.toml`, `ty.toml`); never add
`[tool.ruff]` or `[tool.ty]` to a project's `pyproject.toml`, as that would
shadow it. `AGENTS.md` records the locked design decisions and the reasoning
behind them; read it before changing anything structural.

---

## 2. Developing a project with the template

### Getting started

```bash
make sync                                                                   # create both venvs
uv run --project tooling tooling --app-root app rename-package --name my_proj   # optional, do it first
make check                                                                  # confirm all green
```

**Renaming the package** (`app` → `my_proj`) is a one-off for a fresh
project. It moves `app/src/app/` to `app/src/my_proj/` and updates the package
name and console-script target in `app/pyproject.toml`; `uv.lock` refreshes on
the next `uv run`. Nothing else changes: the directory stays `app/`, the
console script stays `app`, and the Makefile is untouched. It refuses once any
code imports the package by name, so do it before writing code.

### Creating a module

```bash
uv run --project tooling tooling --app-root app create-module --name billing
```

This scaffolds `app/src/<package>/modules/billing/` with its `__init__.py`,
`api.py` and `tests/`. Module names are lowercase snake_case (letters, digits,
single underscores; not a Python keyword). It never overwrites existing files.

### The module rules

- A module's public interface is **`api.py`**, and nothing else. Other modules
  import only `from <package>.modules.<other>.api import <name>`.
- `api.py` defines its public functions directly (they may delegate to
  `internal/`). It doesn't re-export names imported from elsewhere.
- Within a module, and in its own `tests/`, everything (internals included) may
  be imported.
- `__init__.py` files contain only their generated marker docstring. No
  imports, no re-exports, no code.
- Types that cross a module boundary will live in a built-in shared types
  module (not yet created); types used only inside one module live in its
  `internal/types.py`.

### Day-to-day commands

```bash
make check        # run before considering any change finished
make format       # fix formatting and auto-fixable lint errors
make test-app     # just the app's tests
make run          # run the app
uv add --project app <dep>    # add a runtime dependency
```

Agents should use the Makefile targets rather than invoking tools directly:
they run each tool with the right config in the right environment.

---

## 3. Shipping a project

`app/` is a complete, self-contained uv project. Tooling, the Makefile and the
root config files are development-time only, so the app can be shipped without
them: copy (or build from) `app/` alone.

```bash
cd app
uv sync --frozen --no-dev           # install exactly what uv.lock pins, without dev deps (pytest)
uv run --frozen --no-dev app        # run it
uv build --wheel                    # build a wheel (dist/<package>-<version>-py3-none-any.whl)
```

- `--frozen` installs from `uv.lock` as-is, without re-resolving, so what you
  ship is what you tested. Commit `app/uv.lock`.
- The console script is called `app` regardless of the package name. If you
  publish the package and want a branded command, add another entry to
  `[project.scripts]`, e.g. `my-proj = "my_proj.main:main"`.
- Module tests live inside the package, so they're included in the wheel. To
  leave them out, exclude them in `app/pyproject.toml`'s
  `[tool.uv.build-backend]` section.
- Set the project's `version`, `description` and `authors` in
  `app/pyproject.toml` before releasing.
