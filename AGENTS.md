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

### Repo structure: tooling at the root, projects elsewhere

The repo **is tooling**: the `ai-project-template` package, with its
`pyproject.toml` at the repo root (code in `src/tooling/`, tests in
`tests/`). There is no committed example project: projects are generated on
demand, outside this repo. Users don't clone this repo: they run a release of
tooling with `uvx` to create projects in repositories of their own, and each
project then installs that release into its own `.tooling/` environment.
Projects are what get built and shipped; tooling is bespoke tooling that
operates on them. Tooling and a project never share an environment. A uv
workspace was tried and rejected: one shared venv lets project code import
tooling's dependencies (jinja2, grimp, `tooling` itself) undetected. Separate
venvs also keep projects isolated from each other: ty fails an import of one
project from another, since it isn't installed in the importer's venv.

**Invariant: anything that RUNS a project's code lives in that project's
environment; anything that only READS or WRITES project code lives in
tooling's.**

- Tooling (this repo) and every project each have their own
  `pyproject.toml`, `uv.lock`, `.venv`, `.python-version`, `Makefile`,
  `ruff.toml` and `ty.toml`.
- **Projects are self-contained**: everything a project needs to be
  developed and checked is generated into it, so it lives in its own git
  repository. A generated project includes its `Makefile`, `ruff.toml`,
  `ty.toml`, `.gitignore`, `.tooling/pyproject.toml`, `tooling` script and
  `.githooks/pre-commit` (runs `make check`).
  Projects assume git but not a git host, so no CI config is generated: a
  user's pipeline only needs uv and `make check`.
- **`create-project` runs `git init` and enables the hooks**
  (`git config core.hooksPath .githooks`; `codegen/init_git.py`). It skips
  both, with a note, if git isn't installed or the new project is inside an
  existing git repository (there `core.hooksPath` would apply to the whole
  repository). git doesn't copy `core.hooksPath` into clones, so every
  Makefile (projects' and tooling's) has `make setup` to set it once per
  clone. Tooling never makes commits.
- **A project installs its release of tooling into `.tooling/`, an
  environment of its own**: a uv project with no package
  (`[tool.uv] package = false`) whose one dependency is
  `ai-project-template @ git+<repository>@v<version>`. Its `uv.lock`
  (committed) pins the tag's commit and every transitive version; its
  `.venv` is separate from the project's, so the invariant above still holds.
  Projects must work **offline after their first sync**: the network is used
  only to create a project, on the first `make check` of a clone, and to
  upgrade. That's why it isn't `uvx --from git+...@<tag>`, which re-fetches
  the tag on every call (and fails offline). It isn't a dev dependency of the
  project either: that would put tooling in the project's venv, the setup
  the uv workspace was rejected for.
  The project reaches tooling only through two generated files:
  - the `Makefile`'s `TOOLING` variable, `uv run --project .tooling`, for
    checks;
  - the `./tooling` script, the project's way to run the CLI: a pure
    pass-through (`uv run --project <project>/.tooling ai-project-template
    --project-root <project> "$@"`) that knows no commands, so it can't drift
    from the CLI.

  Both honour a `TOOLING` environment variable (`?=` in the Makefile), the
  one way to run a project against a working copy of tooling. Upgrading
  means changing the tag in `.tooling/pyproject.toml`: `uv run` re-locks
  and fetches it on the next command. The tag comes from
  `tooling_release().source` (`codegen/tooling_release.py`), which reads the
  installed package's version and `[project.urls] Repository`, so
  `pyproject.toml` is their single source. ruff and ty run as
  `$(TOOLING) python -m ruff` / `python -m ty`, since they're dependencies of
  the package rather than tooling itself. Don't add other references to
  where tooling comes from. The tests of the pin ask make for the variable's
  value and run the script against a stand-in `uv`, rather than matching the
  files' text, and check that `TOOLING` overrides both.
- **A release fixes what tooling runs with: every direct runtime dependency
  of tooling is pinned exactly (`==`)** in
  `pyproject.toml`, and projects run tooling on the Python in tooling's
  `.python-version` (generated as `.tooling/.python-version` from
  `templates/project/tooling-python-version.j2`). A release is installed
  without tooling's `uv.lock` (each project locks its own), so a range would
  let two projects on the same release get different versions, and so
  different checks and generated code. Ranges usually avoid conflicts with
  other packages, but tooling always runs alone in `.tooling/`, so there are
  none. Transitive dependencies are deliberately not pinned: they follow
  their parents' ranges, which are those packages' promise of compatibility
  (and each project's `.tooling/uv.lock` still fixes them for that project).
  `tests/test_pins.py` checks the pins, and a test of `create-project` checks
  the Python against `.python-version`. This is only tooling's Python: the
  project's code runs on its own (its `.python-version`), and ruff and ty
  check it for the version set in its `ruff.toml` and `ty.toml`.
- **The package is `ai-project-template`, the import package is
  `tooling`** (`[tool.uv.build-backend] module-name`). The command is also
  `ai-project-template`.
- **Nothing depends on anything else.** Tooling treats projects as files on
  disk (paths, parsing); it must never import or install a project's
  package, because that would drag the project's runtime deps into tooling's
  env.
- **Tooling never assumes where a project is.** The project root (the
  directory holding the project's `pyproject.toml`) is the global
  `--project-root` option, taken exactly as given. Without it, the root is
  discovered as uv and ruff discover theirs: the nearest directory, from the
  current one upwards, with a `pyproject.toml`
  (`discover_project_layout`). The nearest one decides even if it isn't a
  valid project (e.g. `.tooling/`'s): discovery never skips it to search
  further up. `./tooling` always passes its own directory, and Make targets
  pass `--project-root .`. There are no paths relative to tooling's own source. Everything inside a project is located via
  `ProjectLayout` (`src/tooling/project_layout.py`), the single place
  that knows a project's internal layout.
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
  `src/tooling/codegen/templates/project/`. There is no rename or
  regenerate-in-place: to recreate a project, delete it and create it again.
- Where dependencies go:
  - runtime dep of project code → `uv add --project <project> <dep>`
  - tool that *runs* project code (pytest) → `uv add --project <project> --dev <dep>`
    (and add it to the project's `pyproject.toml.j2` template if every
    project needs it)
  - tool that *reads/writes* project code (ruff, ty, jinja2, future grimp) →
    `uv add <dep>` from the repo root (runtime deps of tooling, since the
    tooling CLI drives them)
  - dev dep for testing tooling itself → `uv add --dev <dep>`
- **Lint and type-check config is per project.** Each project's `ruff.toml`
  and `ty.toml` are generated from `templates/project/ruff.toml.j2` and
  `ty.toml.j2`; change those templates to change them for every new
  project. The repo root's `ruff.toml` and `ty.toml` are
  hand-written config for tooling's own code and may differ from the
  templates.
- Make runs from the project directory, so ruff and ty find that project's
  config themselves (ruff by walking up from each file, ty by discovering the
  project root from the working directory). ty is given `--python .venv` so
  it checks against the project's venv, not tooling's, in which it runs.
- `.python-version` must be per project: `uv ... --project X` reads it from
  X's directory, not the current one.

### Three front doors: Makefile, tooling CLI, `scripts/`

Each serves one kind of task, so none wraps another. Users only ever see
the first two; `scripts/` is for maintaining this repo.

- **`Makefile`: checks and other fixed actions, one per project.** Every
  project and tooling (at this repo's root) has its own, covering only its
  own directory. One-shot,
  argument-free pipelines: run, get a result. Each holds **no logic and
  takes no arguments**; each target is a single tool invocation in the right
  env.
  - The one exception is `VERBOSE=1` in tooling's `Makefile` (e.g.
    `make check VERBOSE=1`), which shows each check's full output instead
    of only PASSED/FAILED. It changes what's printed, never what runs; don't
    add arguments that change behaviour. Check output comes from
    `scripts/step`, so the Makefile itself stays logic-free.
  - Projects' Makefiles are generated from `templates/project/Makefile.j2`.
    Tooling's own `Makefile` is hand-written and independent of it: it only serves
    developing tooling, so it's kept minimal (e.g. no `sync`, `run` or
    `--python .venv`, since `uv run` syncs tooling's env and ty finds it).
    Changing one doesn't require changing the other.
  - Each check is its own target and `MAKEFLAGS += -k` is set, so
    `make check` runs every check and reports all failures in one run
    (exiting non-zero if any failed). Never put two checks in one recipe:
    make stops a recipe at its first failing line. The one deliberate
    exception is tooling's `lint`, which runs ruff's lint and format check
    together (a lint failure skips the format check; `make format` fixes
    both).
- **Tooling CLI: working with the project source.** Codegen today; later
  dependency-graph building/analysis, etc. Anything with subcommands,
  arguments or options goes here (argparse, testable Python).
  - Don't add Make targets that wrap CLI commands (e.g. no `make module
    NAME=...`); that's a second CLI that drifts.
  - A *check* that needs code (e.g. the future architecture linter) is
    implemented as a tooling CLI command and called from Make as one more
    check target (`--project-root .`), exactly like ruff or ty. That's
    orchestration, not duplication.
  - Commands receive the raw `--project-root` (`None` if not given); those
    that operate on an existing project get it with `cli.utils.project_layout`,
    which validates it, or discovers the project if it's `None`.
    `create-project` makes the project, so it takes the new project's path as
    an argument and rejects `--project-root`.
- **`scripts/`: maintaining this repo itself.** Operations on the template
  repo (today: `scripts/release`), never on a project. Scripts aren't part of
  the package, so they never ship to users, and no Make target or CLI command
  duplicates them. A maintenance operation that takes arguments goes here,
  not in the Makefile (no arguments) or the CLI (ships to every user).
  - `scripts/step` also lives here but isn't a front door: it's the
    Makefile's helper for PASSED/FAILED output, never run directly.
  - Scripts aren't covered by `make check`. Keep them short; if one grows
    real logic, port it to Python with tests.

## Commands

Run everything from the repo root.

Checks and fixed actions (`make` lists them; read the `Makefile` for the
underlying commands):

```bash
make check                    # lint + typecheck + test tooling, all failures reported (run before finishing work)
make check VERBOSE=1          # the same, with each check's full output
make format                   # ruff autofix + format
make setup                    # enable the git hooks (once per clone)
```

To try a generated project by hand, create it outside the repo (or in a
scratch directory). It pins the last release, not the working copy, so
`export TOOLING='uv run --project <path to this repo>'` there: both its
`make` targets and its `./tooling` then use the working copy.
`tests/test_generated_project.py` does this automatically: it runs a
generated project's own `make check` (and `./tooling create-module`) against
the working copy, so a template that breaks a project's checks fails
tooling's.

Working with the source (tooling CLI):

```bash
uv run ai-project-template --help
uv run ai-project-template create-project <path> [--name <package>]
uv run ai-project-template --project-root <project> create-module --name <name>
```

`--project-root` is a global option, so it goes **before** the subcommand.
Without it, commands work on the project containing the current directory
(so from this repo, which is tooling's own project, pass it).

Package and module names must be lowercase snake_case
(`^[a-z][a-z0-9]*(_[a-z0-9]+)*$`, not a Python keyword). `create-project`
defaults the package name to the project directory's name and refuses if the
directory exists. Neither command ever overwrites an existing file.

`uv run` syncs the env first (creating `uv.lock` on first use), so a
project's `make sync` is rarely needed explicitly.

Maintaining this repo (`scripts/`; only with the user's explicit go-ahead,
see Releases):

```bash
scripts/release <major|minor|patch|X.Y.Z>   # bump version, commit, tag, push
```

## Releases

A release is a git tag `v<version>` on this repo; there is no package index.
Generated projects install it from `git+<repo>@v<version>` (in
`.tooling/pyproject.toml`), built from `tooling_release()`, i.e. from `pyproject.toml`'s
`version`, so **the tag and the version must always match**. v0.0.3 was
tagged by hand without bumping the version: its projects pin v0.0.2, which
can't be installed. That's why releases go through a script.

**Release only with `scripts/release <major|minor|patch|X.Y.Z>`**, from the
repo root. It:

1. checks, changing nothing if any fail: on `main`; clean working tree;
   `main` equal to `origin/main` (after a fetch); the new version is `X.Y.Z`
   and newer than the current one; its tag exists neither locally nor on
   `origin`; `make check` passes;
2. sets the version with `uv version` (updates `pyproject.toml` and
   `uv.lock`), commits both as `release v<version>`, and makes an annotated
   tag;
3. asks for confirmation, then pushes `main` and the tag with `git push
   --atomic` (both or neither). Declining leaves the commit and tag local and
   prints how to push them or undo them.

Never tag or edit the version by hand. `.githooks/pre-push` is the backstop:
it refuses to push a `v*` tag unless `pyproject.toml` at the tagged commit
has that version. The `v` prefix is the convention and marks release tags;
keep it.

Released tags are permanent: never move or delete one, since projects pin
them; release a new version instead. Don't run `scripts/release`, tag or
push without the user's explicit go-ahead.

## Git hooks and CI

The repo's hooks are enabled per clone with `make setup` (`git config
core.hooksPath .githooks`):

- `.githooks/pre-commit` runs `make check`. CI
  (`.github/workflows/check.yml`) runs the same script.
- `.githooks/pre-push` refuses release tags that don't match
  `pyproject.toml`'s version (see Releases).

This is separate from the `.githooks/pre-commit` generated into each project,
which just runs `make check` and is for the project's own repository.

- **Never commit or push with `--no-verify`.** If a hook fails, fix the
  cause.
- Hooks only *check*; they never modify files. Keep it that way: files a
  hook rewrites aren't in the commit being made.

## Open questions

- **Static-analysis tooling** for the two architectural properties
  (import-linter, grimp directly, or a bespoke linter).
- **Name of the built-in types module** (to be generated by `create-project`).
- **The AGENTS.md shipped inside generated projects** — not yet written.
- **How projects pick up changes to generated files** (Makefile, config,
  hook) after upgrading tooling: re-render and diff (an
  `update-project` command), or copier. Bumping the pinned version already
  brings new tool versions and checks; only the generated files are missed.
