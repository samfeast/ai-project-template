# AGENTS.md — context for agents working ON this template

> Note: this file is for agents helping *develop this template*, not the
> AGENTS.md that will eventually ship *inside* projects generated from it
> (that one is still to be written — see Open questions).

## What this project is

An AI-first Python project template whose core purpose is **architectural
static linting**. The central concept is the **module**: a component with a
distinct responsibility, a public interface, private internals, and its own
unit tests, living at `<project>/src/<package>/modules/<name>/`.

Two architectural properties will be enforced by static analysis (tooling not
yet chosen — see Open questions):

1. Modules may only import from the **public interface** of other modules,
   never their internals.
2. A **one-way dependency flow** between modules (e.g. layered
   architecture: presentation → domain, never the reverse).

Everything in this repo exists to serve those two properties: the project and
module layout, the codegen CLI, the lint config, and the documentation.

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
- Cross-module import rule: `from <package>.modules.<other>.api import <name>`
  is the only legal cross-module import form.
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
  types module** (a module under `<package>/modules/`, like any other; its
  name is still an open question). It has a fixed place in the dependency
  flow:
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
  This includes `<package>/modules/` and each module's `tests/` and
  `internal/` directories.
- `<project>/src/<package>/__init__.py` anchors the package (needed by
  `uv_build`) and is empty. Every project's console script is called `app`
  and points at `<package>.main:main`, so `uv run app` (and `make run`)
  runs any project.

### Repo structure: independent uv projects (no workspace)

The repo holds **tooling** (`tooling/`) and any number of **projects**, each
a directory at the repo root (`example/` is committed; users add their own).
Projects are what get built and shipped; tooling is bespoke tooling that
operates on them. They share a repository but **not** an environment. A uv
workspace was tried and rejected: one shared venv lets project code import
tooling's dependencies (jinja2, grimp, `tooling` itself) undetected. Separate
venvs also keep projects isolated from each other: ty fails an import of one
project from another, since it isn't installed in the importer's venv.

**Invariant: anything that RUNS a project's code lives in that project's
environment; anything that only READS or WRITES project code lives in
tooling's.**

- Every project and `tooling/` has its own `pyproject.toml`, `uv.lock`,
  `.venv`, `.python-version`, `Makefile`, `ruff.toml` and `ty.toml`. Nothing
  project-related lives at the repo root: no `pyproject.toml`, `Makefile` or
  shared config.
- **Projects are self-contained**, as a step towards shipping tooling as a
  versioned release (see Open questions): everything a project needs to be
  developed and checked is generated into it. A generated project includes
  its `Makefile`, `ruff.toml`, `ty.toml`, `.gitignore` and
  `.githooks/pre-commit` (which runs `make check`), so it can become its own
  git repository.
- **The one place a project assumes where tooling is:** the `TOOLING`
  variable in its generated `Makefile` (`uv run --project ../tooling`), so
  for now a project must sit next to `tooling/`. This is temporary: it will
  become a pinned release of tooling. Don't add other references to
  tooling's location.
- **Nothing depends on anything else.** Tooling treats projects as files on
  disk (paths, parsing); it must never import or install a project's
  package, because that would drag the project's runtime deps into tooling's
  env.
- **Tooling never assumes where a project is.** The project root (the
  directory holding the project's `pyproject.toml`) is always passed in via
  the required global `--project-root` option; there are no paths relative to
  tooling's own source. Everything inside a project is located via
  `ProjectLayout` (`tooling/src/tooling/project_layout.py`), the single place
  that knows a project's internal layout. This keeps tooling separable into
  a different repository later.
- **Tooling never assumes a project's package name either.**
  `resolve_project_layout` reads it from the project's `pyproject.toml`: the
  package name **is** the `[project] name`, which must already be a valid
  snake_case package name (so `uv_build` maps it to itself and the two always
  agree). Names `uv_build` would normalise (`My-Proj`) and
  `[tool.uv.build-backend] module-name` overrides are rejected, not
  supported. Everything uses `ProjectLayout.package_name` / `package_path`. Never hardcode a package
  name in tooling code or templates (templates get `{{ PACKAGE_NAME }}`). The
  tooling test fixtures run under both `example` and `my_proj` to catch this.
- **Projects are generated, never edited into shape.** `create-project`
  renders a new project from the templates in
  `tooling/src/tooling/codegen/templates/project/`. There is no rename or
  regenerate-in-place: to recreate a project, delete it and create it again.
  `example/` must always be exactly what `create-project --name example`
  generates (plus its `uv.lock`): after changing the project templates,
  regenerate it with `rm -rf example` and then `create-project`. The
  pre-commit hook enforces this.
- Where dependencies go:
  - runtime dep of project code → `uv add --project <project> <dep>`
  - tool that *runs* project code (pytest) → `uv add --project <project> --dev <dep>`
    (and add it to the project's `pyproject.toml.j2` template if every
    project needs it)
  - tool that *reads/writes* project code (ruff, ty, jinja2, future grimp) →
    `uv add --project tooling <dep>` (runtime deps of tooling, since the
    tooling CLI drives them)
  - dev dep for testing tooling itself → `uv add --project tooling --dev <dep>`
- **Lint and type-check config is per project.** Each project's `ruff.toml`
  and `ty.toml` are generated from `templates/project/ruff.toml.j2` and
  `ty.toml.j2`; change those templates (and regenerate `example/`) to change
  them for every new project. `tooling/ruff.toml` and `tooling/ty.toml` are
  hand-written config for tooling's own code and may differ from the
  templates.
- Make runs from the project directory, so ruff and ty find that project's
  config themselves (ruff by walking up from each file, ty by discovering the
  project root from the working directory). ty is given `--python .venv` so
  it checks against the project's venv, not tooling's, in which it runs.
- `.python-version` must be per project: `uv ... --project X` reads it from
  X's directory, not the repo root.

### Two front doors: Makefile vs tooling CLI

The two are split by kind of task, so they never wrap each other:

- **`Makefile`: checks and other fixed actions, one per project.** Every
  project and `tooling/` has its own, covering only its own directory; run
  it with `make -C <dir> <target>` (e.g. `make -C example check`). One-shot,
  argument-free pipelines: run, get a result. Each holds **no logic and
  takes no arguments**; each target is a single tool invocation in the right
  env.
  - Projects' Makefiles are generated from `templates/project/Makefile.j2`;
    `tooling/Makefile` is hand-written but follows the same shape. Keep the
    two in step when changing a target that both have.
  - Each check is its own target and `MAKEFLAGS += -k` is set, so
    `make check` runs every check and reports all failures in one run
    (exiting non-zero if any failed). Never put two checks in one recipe:
    make stops a recipe at its first failing line.
  - There is deliberately no Makefile that runs across every project; the
    repo-level hook (below) does that.
- **Tooling CLI: working with the project source.** Codegen today; later
  dependency-graph building/analysis, etc. Anything with subcommands,
  arguments or options goes here (argparse, testable Python).
  - Don't add Make targets that wrap CLI commands (e.g. no `make module
    NAME=...`); that's a second CLI that drifts.
  - A *check* that needs code (e.g. the future architecture linter) is
    implemented as a tooling CLI command and called from Make as one more
    check target (`--project-root .`), exactly like ruff or ty. That's
    orchestration, not duplication.
  - Commands receive the raw `--project-root`; those that operate on an
    existing project validate it with `resolve_project_layout` themselves
    (`create-project` runs before there is anything to validate).

## Commands

Run everything from the repo root, using `make -C <dir>` rather than `cd`.

Checks and fixed actions, per project (`make -C <dir>` lists them; read the
project's `Makefile` for the underlying commands):

```bash
make -C <project> check       # lint + typecheck + test, all failures reported (run before finishing work)
make -C tooling check         # the same, for tooling itself
make -C <project> lint        # ruff check + format check
make -C <project> typecheck   # ty against the project's own venv
make -C <project> test        # pytest in the project's env
make -C <project> format      # ruff autofix + format
make -C <project> sync        # sync the project's venv (rarely needed: uv run syncs)
make -C <project> run         # run the project's `app` console script
```

Working with the source (tooling CLI):

```bash
uv run --project tooling tooling --project-root <project> --help
uv run --project tooling tooling --project-root <project> create-project [--name <package>]
uv run --project tooling tooling --project-root <project> create-module --name <name>
```

`--project-root` is a global option, so it goes **before** the subcommand.

Package and module names must be lowercase snake_case
(`^[a-z][a-z0-9]*(_[a-z0-9]+)*$`, not a Python keyword). `create-project`
defaults the package name to the project directory's name and refuses if the
directory exists. Neither command ever overwrites an existing file.

`uv run --project X ...` syncs X's env (creating `uv.lock` on first use), so
`make -C <project> sync` is rarely needed explicitly.

## Pre-commit hook and CI

The repo-level `.githooks/pre-commit` (enabled per clone with `git config
core.hooksPath .githooks`) runs `make -C <project> check` for each project
with staged changes (every project if `tooling/` or `.githooks/` changed,
since every project runs tooling's ruff and ty), then checks that `example/`
matches a fresh `create-project` (ignoring `uv.lock`; skipped if `example/`
has been deleted). CI runs the same script with `--all`.

This is separate from the `.githooks/pre-commit` generated into each project
(including `example/`), which just runs `make check` and is for the
project's own repository once it has one.

- **Never commit with `--no-verify`.** If the hook fails, fix the cause: for
  a stale example, regenerate it as described above.
- The hook only *checks*; it never modifies files. Keep it that way: files a
  hook rewrites aren't in the commit being made.
- The project-selection and example-diff logic lives in the hook script, not
  the Makefile (which stays logic-free and per project) and not in tooling
  (which must never know where a particular project, like `example/`, is).

## Open questions

- **Static-analysis tooling** for the two architectural properties
  (import-linter, grimp directly, or a bespoke linter).
- **Name of the built-in types module** (to be generated by `create-project`).
- **The AGENTS.md shipped inside generated projects** — not yet written.
- **Shipping tooling as a release.** Decided direction: publish tooling as a
  versioned package, run with `uvx`, so each user project lives in its own
  repo and pins a tooling version; `example/` stays in this repo as the
  reference output. Done so far: projects are self-contained (own Makefile
  and config). Still to do: choose a package name, switch the generated
  Makefile's `TOOLING` from `../tooling` to the pinned release (overridable
  so this repo checks `example/` against local tooling), generate a CI
  workflow into projects, publish, and decide how projects pick up changes
  to generated files (re-render and diff, or copier).
