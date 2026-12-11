# AI-first Python project template

A Python project template for AI-assisted development, where good structure
is **enforced by tooling, not left to convention**. Coding agents copy whatever
patterns they find in a codebase, so this template makes the architecture
explicit and checkable, so that breaking it fails a check.

The central concept is the **module**: a component with a distinct
responsibility, a public interface (`api.py`), private internals and its own
unit tests. The template ships with:

- a fixed project layout built around modules;
- a **tooling CLI** that generates code (new projects and modules), so new code
  starts in the right shape;
- a **Makefile** of argument-free checks (lint, type check, test), run per
  project, which agents and CI use to verify their work.

Static analysis for the two architectural rules (modules only import each
other's `api.py`; dependencies flow one way between modules) is planned but not
yet implemented. Until then those rules are documented in `AGENTS.md`.

> **Status:** early. Creating projects and modules works today; the
> architectural linters are still to come.

## Prerequisites

- [uv](https://docs.astral.sh/uv/) (installs Python 3.14 for you as needed)
- `make`

After cloning, enable the repo's git hooks (once per clone):

```bash
git config core.hooksPath .githooks
```

## Repository layout

```
.
├── tooling/                  # the CLI and everything needed to manage projects
├── example/                  # an example project, exactly as `create-project` generates it
│   ├── pyproject.toml
│   └── src/example/          # the project's package
│       ├── main.py           # entry point of the `app` console script
│       └── modules/
│           └── <module>/
│               ├── __init__.py   # marker only, never edited
│               ├── api.py        # the module's public interface
│               ├── internal/     # private implementation (add it when needed)
│               └── tests/        # the module's unit tests
├── <your project>/           # any number of your own projects, same layout
├── .githooks/pre-commit      # runs the checks before each commit (and in CI)
├── Makefile                  # checks and fixed actions, per project
├── ruff.toml, ty.toml        # lint and type-check config shared by every project
└── AGENTS.md                 # context for agents developing this template
```

Every Makefile target takes the project from its name: `make check-example`
checks `example/`, and `make check-tooling` checks the tooling itself. Run
`make` on its own to list the targets.

---

## 1. Contributing to, extending or forking the template

### How the repo is organised

**Independent uv projects, no workspace.** `tooling/` and every project each
have their own `pyproject.toml`, `uv.lock`, `.venv` and `.python-version`, and
none depends on another. The rule that decides where something goes:

> Anything that **runs** a project's code lives in that project's environment;
> anything that only **reads or writes** project code lives in tooling's.

So pytest is a dev dependency of each project, while ruff, ty and jinja2 are
tooling dependencies. Tooling treats projects as files on disk: it never
imports or installs a project's package. It doesn't assume where a project is
(the project root is always passed with `--project-root`), and it doesn't
hardcode package names: it reads them from each project's `pyproject.toml`,
the same way the build backend does. Separate venvs also keep projects apart:
importing one project from another fails the type check.

| Adding... | Command |
|---|---|
| a runtime dependency of a project | `uv add --project <project> <dep>` |
| a tool that runs project code (e.g. pytest plugins) | `uv add --project <project> --dev <dep>` |
| a tool that reads/writes project code (linters, codegen) | `uv add --project tooling <dep>` |
| a dev dependency for testing tooling itself | `uv add --project tooling --dev <dep>` |

### Makefile vs tooling CLI

The two front doors are split by kind of task, and never wrap each other:

- **Makefile: checks and other fixed actions, one project at a time.**
  One-shot, argument-free, logic-free targets; each is a single tool
  invocation in the right environment, with the project given in the target
  name. `MAKEFLAGS += -k` means `make check-<project>` runs every check and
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
make check-tooling        # lint, typecheck and test the tooling
make check-example        # the same for the example project
make format-tooling       # ruff autofix + format
uv run --project tooling tooling --project-root <project> --help
```

### The pre-commit hook

`.githooks/pre-commit` (enabled with `git config core.hooksPath .githooks`)
runs before every commit:

- `make check-<project>` for every project the commit touches (`tooling`
  included). Changing `ruff.toml`, `ty.toml`, the `Makefile` or the hook
  itself checks every project.
- a check that `example/` is exactly what `create-project` generates (apart
  from `uv.lock`). It fails if you've changed the project templates without
  regenerating the example, or edited the example by hand. It's skipped if
  you've deleted `example/`.

CI (`.github/workflows/check.yml`) runs the same script with `--all`, on
every project. The make checks see the working tree, so unstaged changes are
checked too; the example check compares against what's staged.

### Extending

- **A new CLI command:** add `tooling/src/tooling/cli/<name>_command.py` with a
  `register(subparsers)` function (see `create_module_command.py`), and register
  it in `cli/main.py`. Commands receive the `--project-root` path; ones that
  work on an existing project validate it with `resolve_project_layout`. They
  return a `Result`, and returned `Error`s are reported by the CLI without a
  traceback.
- **A new check:** add a pattern target (`<name>-%`) using the `step` macro,
  and add it to `check-%` (or `lint-%`). No target prefix may be a prefix of
  another: macOS's make 3.81 picks the first matching pattern, not the most
  specific.
- **A new file in generated modules or projects:** add a Jinja template under
  `tooling/src/tooling/codegen/templates/module/` or `.../project/`, and a
  `TemplateFile` entry in `codegen/module_structure.py` or
  `codegen/project_structure.py`. Module templates receive `PACKAGE_NAME` and
  `MODULE_NAME`, project templates `PACKAGE_NAME`, plus any variables set on
  the `TemplateFile`.
- **After changing the project templates,** regenerate the example so it
  stays exactly what `create-project` produces:
  ```bash
  rm -rf example
  uv run --project tooling tooling --project-root example create-project
  make check-example
  ```
- **Locating anything in a project:** go through `ProjectLayout`
  (`tooling/src/tooling/project_layout.py`), the single place that knows a
  project's layout. Never hardcode a package name in tooling code or
  templates; tooling's test fixtures run under both `example` and `my_proj` to
  catch it.

Shared config lives at the repo root (`ruff.toml`, `ty.toml`); never add
`[tool.ruff]` or `[tool.ty]` to a project's `pyproject.toml`, as that would
shadow it. `AGENTS.md` records the locked design decisions and the reasoning
behind them; read it before changing anything structural.

---

## 2. Developing a project with the template

### Creating your project

```bash
uv run --project tooling tooling --project-root my_proj create-project
make check-my_proj
```

This generates `my_proj/` with the package `my_proj`; the package name
defaults to the directory's name (pass `--name` to choose another). The first
`make` target creates the project's venv and `uv.lock`. `example/` is there
for reference; delete it whenever you like.

To start over, or to rename a project, delete the directory and create it
again (`create-project` refuses to touch a directory that already exists).

### Creating a module

```bash
uv run --project tooling tooling --project-root my_proj create-module --name billing
```

This scaffolds `my_proj/src/my_proj/modules/billing/` with its `__init__.py`,
`api.py` and `tests/`. Package and module names are lowercase snake_case
(letters, digits, single underscores; not a Python keyword). Neither command
ever overwrites existing files.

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
make check-my_proj        # run before considering any change finished
make format-my_proj       # fix formatting and auto-fixable lint errors
make test-my_proj         # just the tests
make run-my_proj          # run the project
uv add --project my_proj <dep>    # add a runtime dependency
```

Agents should use the Makefile targets rather than invoking tools directly:
they run each tool with the right config in the right environment.

---

## 3. Shipping a project

Each project directory is a complete, self-contained uv project. Tooling, the
Makefile and the root config files are development-time only, so a project can
be shipped without them: copy (or build from) its directory alone.

```bash
cd my_proj
uv sync --frozen --no-dev           # install exactly what uv.lock pins, without dev deps (pytest)
uv run --frozen --no-dev app        # run it
uv build --wheel                    # build a wheel (dist/my_proj-<version>-py3-none-any.whl)
```

- `--frozen` installs from `uv.lock` as-is, without re-resolving, so what you
  ship is what you tested. Commit the project's `uv.lock`.
- The console script is called `app` in every project. If you publish the
  package and want a branded command, add another entry to
  `[project.scripts]`, e.g. `my-proj = "my_proj.main:main"`.
- Module tests live inside the package, so they're included in the wheel. To
  leave them out, exclude them in the `[tool.uv.build-backend]` section of the
  project's `pyproject.toml`.
- Set the project's `version` and `description` (and add `authors`) in its
  `pyproject.toml` before releasing.
