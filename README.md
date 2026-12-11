# AI-first Python project template

A Python project template for AI-assisted development, where good structure
is **enforced by tooling, not left to convention**. Coding agents copy whatever
patterns they find in a codebase, so this template makes the architecture
explicit and checkable, so that breaking it fails a check.

The central concept is the **module**: a component with a distinct
responsibility, a public interface (`api.py`), private internals and its own
unit tests. The template provides:

- a fixed project layout built around modules;
- a **CLI**, `ai-project-template`, that generates code (new projects and
  modules), so new code starts in the right shape;
- a **Makefile** in every project of argument-free checks (lint, type check,
  test), which agents and CI use to verify their work.

Static analysis for the two architectural rules (modules only import each
other's `api.py`; dependencies flow one way between modules) is planned but not
yet implemented. Until then those rules are documented in `AGENTS.md`.

> **Status:** early. Creating projects and modules works today; the
> architectural linters are still to come.

## Prerequisites

- [uv](https://docs.astral.sh/uv/) (installs Python 3.14 for you as needed)
- `make`

---

## 1. Developing a project with the template

You don't clone this repository: the CLI is released as git tags of it, and
[`uvx`](https://docs.astral.sh/uv/guides/tools/) runs a release in an
isolated environment of its own.

In the commands below, replace `vX.Y.Z` with a release. To list the
releases, see the repository's
[tags](https://github.com/samfeast/ai-project-template/tags) or run:

```bash
git ls-remote --tags https://github.com/samfeast/ai-project-template
```

### Creating your project

```bash
uvx --from 'git+https://github.com/samfeast/ai-project-template@vX.Y.Z#subdirectory=tooling' \
    ai-project-template --project-root my_proj create-project
cd my_proj
git init
git config core.hooksPath .githooks   # runs `make check` before each commit
make check
```

This generates `my_proj/` with the package `my_proj`; the package name
defaults to the directory's name (pass `--name` to choose another). The first
`make` target creates the project's venv and `uv.lock`. To start over, delete
the directory and create it again (`create-project` refuses to touch a
directory that already exists).

A generated project is complete on its own:

```
my_proj/
├── pyproject.toml, uv.lock, .python-version
├── Makefile                  # checks and actions: make check, make run...
├── ruff.toml, ty.toml        # lint and type-check config
├── .githooks/pre-commit      # runs `make check` before each commit
└── src/my_proj/              # the project's package
    ├── main.py               # entry point of the `app` console script
    └── modules/
        └── <module>/
            ├── __init__.py   # marker only, never edited
            ├── api.py        # the module's public interface
            ├── internal/     # private implementation (add it when needed)
            └── tests/        # the module's unit tests
```

The Makefile pins the release of the template it was created with (the
`TOOLING` line), which also fixes the versions of ruff and ty, so every
machine runs the same checks. To upgrade, change the version in that line.

No CI configuration is generated, since that depends on where you host the
repository. To add CI, have a pipeline install [uv](https://docs.astral.sh/uv/)
and run `make check`: the same checks as the pre-commit hook.

### Creating a module

From inside the project, using the release your Makefile pins (its
`TOOLING` line; running `make` on its own prints the exact command):

```bash
uvx --from 'git+https://github.com/samfeast/ai-project-template@vX.Y.Z#subdirectory=tooling' \
    ai-project-template create-module --name billing
```

To avoid typing that, install the CLI once with `uv tool install` (same
`--from` URL); then it's just `ai-project-template create-module --name
billing`. Keep the installed version the same as the one your Makefile pins.

This scaffolds `src/my_proj/modules/billing/` with its `__init__.py`,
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
make check                # run before considering any change finished
make format               # fix formatting and auto-fixable lint errors
make test                 # just the tests
make run                  # run the project
uv add <dep>              # add a runtime dependency
```

Run `make` on its own to list every target. Agents should use the Makefile
targets rather than invoking tools directly: they run each tool with the
right config in the right environment.

### Shipping a project

The Makefile, lint config and the template's CLI are development-time only;
the project builds and ships as a plain uv project.

```bash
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

---

## 2. Contributing to, extending or forking the template

### Repository layout

```
.
├── tooling/                  # the ai-project-template package: CLI, templates, config
│   ├── Makefile              # checks for tooling itself: make -C tooling check
│   └── ruff.toml, ty.toml    # lint and type-check config for tooling itself
├── example/                  # an example project, exactly as `create-project` generates it
├── .githooks/pre-commit      # this repo's checks, before each commit (and in CI)
├── .github/workflows/        # CI for this repo: checks, and a check of each release
└── AGENTS.md                 # context for agents developing this template
```

After cloning, enable the repo's git hook (once per clone):

```bash
git config core.hooksPath .githooks
```

### How the repo is organised

**Independent uv projects, no workspace.** `tooling/` and `example/` each
have their own `pyproject.toml`, `uv.lock`, `.venv` and `.python-version`, and
neither depends on the other. The rule that decides where something goes:

> Anything that **runs** a project's code lives in that project's environment;
> anything that only **reads or writes** project code lives in tooling's.

So pytest is a dev dependency of each project, while ruff, ty and jinja2 are
tooling dependencies. Tooling treats projects as files on disk: it never
imports or installs a project's package. It doesn't assume where a project is
(the project root is passed with `--project-root`, defaulting to the current
directory), and it doesn't hardcode package names: it reads them from each
project's `pyproject.toml`, the same way the build backend does.

The package is called `ai-project-template` (so is its command), but its
import package is still `tooling`.

| Adding... | Command |
|---|---|
| a tool that runs project code (e.g. pytest plugins), for every project | add it to `templates/project/pyproject.toml.j2` |
| a tool that reads/writes project code (linters, codegen) | `uv add --project tooling <dep>` (pin exactly, see below) |
| a dev dependency for testing tooling itself | `uv add --project tooling --dev <dep>` |

### Makefile vs tooling CLI

The two front doors are split by kind of task, and never wrap each other:

- **Makefile: checks and other fixed actions, one per project.** One-shot,
  argument-free, logic-free targets; each is a single tool invocation in the
  right environment. `MAKEFLAGS += -k` means `make check` runs every check
  and reports all failures in one go. Keep one check per target: make stops
  a recipe at its first failing line.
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
make -C tooling check     # lint, typecheck and test the tooling
make -C tooling format    # ruff autofix + format
make -C example check TOOLING='uv run --project ../tooling'   # check the example with your local tooling
uv run --project tooling ai-project-template --project-root <project> --help
```

`example/`'s Makefile pins a released version, like any generated project,
which won't exist yet while you're working on the next one; the `TOOLING`
override runs your working copy of tooling instead.

### The pre-commit hook

`.githooks/pre-commit` runs before every commit:

- `make -C <project> check` for every project the commit touches (`tooling`
  and `example`), with `example/` checked against the local tooling. Changing
  `tooling/` or the hook itself checks both.
- a check that `example/` is exactly what `create-project` generates (apart
  from `uv.lock`). It fails if you've changed the project templates without
  regenerating the example, or edited the example by hand.

CI (`.github/workflows/check.yml`) runs the same script with `--all`. The
make checks see the working tree, so unstaged changes are checked too; the
example check compares against what's staged.

### Extending

- **A new CLI command:** add `tooling/src/tooling/cli/<name>_command.py` with a
  `register(subparsers)` function (see `create_module_command.py`), and register
  it in `cli/main.py`. Commands receive the `--project-root` path; ones that
  work on an existing project validate it with `resolve_project_layout`. They
  return a `Result`, and returned `Error`s are reported by the CLI without a
  traceback.
- **A new check:** add a target using the `step` macro to
  `tooling/src/tooling/codegen/templates/project/Makefile.j2`, and add it to
  `check` (or `lint`). If tooling should run it too, add it to
  `tooling/Makefile` as well.
- **A new file in generated modules or projects:** add a Jinja template under
  `tooling/src/tooling/codegen/templates/module/` or `.../project/`, and a
  `TemplateFile` entry in `codegen/module_structure.py` or
  `codegen/project_structure.py`. Module templates receive `PACKAGE_NAME` and
  `MODULE_NAME`, project templates `PACKAGE_NAME` and `TOOLING_SOURCE`, plus
  any variables set on the `TemplateFile`.
- **After changing the project templates,** regenerate the example so it
  stays exactly what `create-project` produces:
  ```bash
  rm -rf example
  uv run --project tooling ai-project-template --project-root example create-project
  make -C example check TOOLING='uv run --project ../tooling'
  ```
- **Locating anything in a project:** go through `ProjectLayout`
  (`tooling/src/tooling/project_layout.py`), the single place that knows a
  project's layout. Never hardcode a package name in tooling code or
  templates; tooling's test fixtures run under both `example` and `my_proj` to
  catch it.
- **Dependencies of tooling that projects run (ruff, ty, ...) are pinned
  exactly** (`==`) in `tooling/pyproject.toml`. A released package is
  installed without tooling's `uv.lock`, so a range would let two projects
  on the same release get different versions.

`AGENTS.md` records the locked design decisions and the reasoning behind them;
read it before changing anything structural.

### Releasing

A release is a git tag `v<version>` on this repo; there's no package index.

1. Set the new `version` in `tooling/pyproject.toml`.
2. Regenerate `example/` (its Makefile pins the new version) and commit.
3. Tag and push:
   ```bash
   git tag v0.2.0
   git push origin v0.2.0
   ```

Pushing the tag runs `.github/workflows/release-check.yml`, which tests the
release as a user gets it: it installs the tag from GitHub with `uvx`,
creates a project and a module, checks that the generated Makefile pins the
tag (catching a forgotten version bump), and runs the project's `make check`
unmodified. Everything else in this repo checks `example/` against the local
tooling, so this is the only check of the real `TOOLING` line. To re-check an
existing release, run the workflow manually and choose the tag under "Use
workflow from".

Releases can't be changed once projects use them: never move or delete a
pushed tag; release a new version instead. If release-check fails, fix the
problem and release a new version.
