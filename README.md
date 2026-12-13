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

You don't clone this repository: the CLI is released as git tags of it. You
create a project with [`uvx`](https://docs.astral.sh/uv/guides/tools/), which
runs a release without installing it. The project then installs that
release into an environment of its own, `.tooling/`, so after its first
`make check` everything works offline.

In the commands below, replace `vX.Y.Z` with a release. To list the releases, see the repository's
[tags](https://github.com/samfeast/ai-project-template/tags) or run:

```bash
git ls-remote --tags https://github.com/samfeast/ai-project-template
```

### Creating your project

```bash
uvx --from 'git+https://github.com/samfeast/ai-project-template@vX.Y.Z' \
    ai-project-template create-project my_proj
cd my_proj
make check
```

This generates `my_proj/` with the package `my_proj`; the package name
defaults to the directory's name (pass `--name` to choose another). It also
runs `git init` and enables the project's pre-commit hook, which runs `make
check` before each commit. It skips both, with a note, if git isn't installed
or `my_proj/` would be inside an existing git repository. The hook
setting isn't copied when a repository is cloned, so run `make setup` once in
every new clone. Projects assume git, but not a git host.

The first `make check` needs the network: it creates the project's venv and
`uv.lock`, and tooling's (in `.tooling/`). After that, `make` and
`./tooling` work offline. Commit both `uv.lock` files. To start over, delete
the directory and create it again (`create-project` refuses to touch a
directory that already exists).

A generated project is complete on its own:

```
my_proj/
├── pyproject.toml, uv.lock, .python-version
├── .tooling/                 # tooling's environment, separate from the project's
│   ├── pyproject.toml        # the release of the template this project uses
│   ├── uv.lock               # its exact commit, and its dependencies' versions
│   └── .python-version       # the Python tooling runs on (not the project's)
├── tooling                   # runs that release's CLI: ./tooling --help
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

`.tooling/pyproject.toml` pins the release of the template the project was
created with, and `.tooling/uv.lock` locks its exact commit and the versions
of its dependencies, ruff and ty included, so every machine runs the same
checks. `.tooling/.python-version` is the Python tooling runs on. It's
independent of the project's: your code runs on the Python in the project's
`.python-version`, and ruff and ty check it for the version set in `ruff.toml`
and `ty.toml`. Both the Makefile and
`./tooling` run tooling from there, in `.tooling/.venv`. That's an
environment of its own, so the project's code can't import tooling or its
dependencies by accident.

`./tooling --version` shows the release a project uses. To upgrade, change
the version in the tag in `.tooling/pyproject.toml`
(`...@vX.Y.Z`). The next `make` or `./tooling` command fetches the new
release and updates `.tooling/uv.lock`. Only the checks and the CLI are
upgraded: files the project was generated with, like the Makefile, are not.

Projects created before v0.0.6 have a `.tooling-version` file and run tooling
with `uvx`, which needs the network for every check. To move one to this
setup, copy `.tooling/`, `tooling` and the Makefile's `TOOLING` line from a
newly created project, and delete `.tooling-version`.

No CI configuration is generated, since that depends on where you host the
repository. To add CI, have a pipeline install [uv](https://docs.astral.sh/uv/)
and run `make check`: the same checks as the pre-commit hook.

### Creating a module

Use the project's `./tooling` script, from anywhere inside the project:

```bash
./tooling create-module --name billing
```

`./tooling` runs the CLI at the release pinned in `.tooling/`, always on this
project: it passes its own directory as `--project-root`. `./tooling --help`
lists the commands.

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
├── pyproject.toml, uv.lock   # the ai-project-template package
├── src/tooling/              # its code: the CLI, codegen and project templates
├── tests/                    # its tests
├── Makefile                  # checks for the package itself: make check
├── scripts/step              # runs one check, printing PASSED/FAILED
├── scripts/release           # makes a release: version, commit, tag, push
├── ruff.toml, ty.toml        # lint and type-check config for the package itself
├── .githooks/                # pre-commit: this repo's checks (also run in CI)
│                             # pre-push: refuses release tags that don't match the version
├── .github/workflows/        # CI for this repo: the same checks as the hook
└── AGENTS.md                 # context for agents developing this template
```

After cloning, enable the repo's git hooks (once per clone):

```bash
make setup
```

### How the repo is organised

**Tooling and projects never share an environment.** The repo is the
`ai-project-template` package (called *tooling* throughout); every generated
project has its own `pyproject.toml`, `uv.lock`, `.venv` and
`.python-version`, and neither depends on the other. The rule that decides where something goes:

> Anything that **runs** a project's code lives in that project's environment;
> anything that only **reads or writes** project code lives in tooling's.

So pytest is a dev dependency of each project, while ruff, ty and jinja2 are
tooling dependencies. Tooling treats projects as files on disk: it never
imports or installs a project's package. It doesn't assume where a project is
(the project root is passed with `--project-root`, or discovered from the
current directory upwards, as uv and ruff do), and it doesn't hardcode package names: it reads them from each
project's `pyproject.toml`, the same way the build backend does.

The package is called `ai-project-template` (so is its command), but its
import package is still `tooling`.

| Adding... | Command |
|---|---|
| a tool that runs project code (e.g. pytest plugins), for every project | add it to `templates/project/pyproject.toml.j2` |
| a tool that reads/writes project code (linters, codegen) | `uv add <dep>==<version>` (pin exactly, see below) |
| a dev dependency for testing tooling itself | `uv add --dev <dep>` |

### Makefile, tooling CLI and `scripts/`

There are three front doors, each for one kind of task, and none wraps
another. Users of the template only ever see the first two.

- **Makefile: checks and other fixed actions, one per project.** One-shot,
  argument-free, logic-free targets; each is a single tool invocation in the
  right environment. `MAKEFLAGS += -k` means `make check` runs every check
  and reports all failures in one go. Keep one check per target: make stops
  a recipe at its first failing line.
- **Tooling CLI: working with the project source.** Anything with
  subcommands, arguments or options (codegen today; dependency-graph analysis
  later). It's argparse plus ordinary, testable Python.
- **`scripts/`: maintaining this repo itself.** Operations on the template
  repo, never on a project; today that's `scripts/release`. Scripts aren't
  part of the package, so they never ship to users. (`scripts/step` is the
  Makefile's helper for PASSED/FAILED output, not something you run.)

A check that needs real code (such as the future architecture linter) is
written as a tooling CLI command, then called from a Make target like any other
check. Don't add Make targets that wrap CLI commands for convenience (e.g.
`make module NAME=...`): that's a second CLI that drifts out of sync with the
real one.

### Key commands

From the repo root:

```bash
make check                # lint, typecheck and test the tooling
make check VERBOSE=1      # the same, showing each check's full output
make format               # ruff autofix + format
uv run ai-project-template --help
uv run ai-project-template create-project <path>   # a project, from your working copy
scripts/release patch     # make a release (see Releasing below)
```

To try a generated project by hand, create one in a scratch directory with
`create-project`. It pins the latest release, not your working copy, so set
`TOOLING` to run your working copy instead; both the Makefile and `./tooling`
use it:

```bash
export TOOLING='uv run --project <path to this repo>'
make check
./tooling create-module --name billing
```

`tests/test_generated_project.py` does the same: it creates a project and a
module, then runs the project's own `make check` with your working copy.

### The git hooks

Enabled once per clone with `make setup` (which runs `git config core.hooksPath .githooks`):

- `.githooks/pre-commit` runs `make check` before every commit. CI
  (`.github/workflows/check.yml`) runs the same script. The checks see the
  working tree, so unstaged changes are checked too.
- `.githooks/pre-push` refuses to push a release tag that doesn't match the
  version in `pyproject.toml` (see Releasing).

### Extending

- **A new CLI command:** add `src/tooling/cli/<name>_command.py` with a
  `register(subparsers)` function (see `create_module_command.py`), and register
  it in `cli/main.py`. Commands receive the `--project-root` path (`None`
  if not given); ones that work on an existing project get it with
  `cli.utils.project_layout`, which validates it or discovers the project. They
  return a `Result`, and returned `Error`s are reported by the CLI without a
  traceback.
- **A new check:** add a target using the `step` macro to
  `src/tooling/codegen/templates/project/Makefile.j2`, and add it to
  `check` (or `lint`). The repo's own `Makefile` is separate and kept
  minimal; add the check there too only if tooling's own code needs it.
- **A new file in generated modules or projects:** add a Jinja template under
  `src/tooling/codegen/templates/module/` or `.../project/`, and a
  `TemplateFile` entry in `codegen/module_structure.py` or
  `codegen/project_structure.py`. Module templates receive `PACKAGE_NAME` and
  `MODULE_NAME`, project templates `PACKAGE_NAME` and `TOOLING_SOURCE` (the
  uv source of this release, `git+<repository>@v<version>`), plus
  any variables set on the `TemplateFile`.
- **Locating anything in a project:** go through `ProjectLayout`
  (`src/tooling/project_layout.py`), the single place that knows a
  project's layout. Never hardcode a package name in tooling code or
  templates; tooling's test fixtures run under both `example` and `my_proj` to
  catch it.
- **Every direct runtime dependency of tooling is pinned exactly** (`==`)
  in `pyproject.toml`. A released package is installed without tooling's
  `uv.lock`, so a range would let two projects on the same release get
  different versions. Their own dependencies follow their ranges (e.g.
  jinja2's markupsafe). `tests/test_pins.py` fails if a direct dependency
  isn't pinned. Projects also run tooling on the Python in this repo's
  `.python-version`, through `templates/project/tooling-python-version.j2`;
  change both together (a test checks they match).

`AGENTS.md` records the locked design decisions and the reasoning behind them;
read it before changing anything structural.

### Releasing

A release is a git tag `v<version>` on this repo; there's no package index.
A generated project pins the release it was created with (in its
`.tooling/pyproject.toml`), and that pin is built from the `version` in
`pyproject.toml`. So **the version
and the tag must always change together**: never tag or edit the version by
hand. `scripts/release` does both.

**1. Get `main` ready.** Merge everything that belongs in the release and
push it, so your `main` matches `origin/main` and the working tree is clean.

**2. Run the script** from the repo root, with the kind of bump or an exact
version:

```bash
scripts/release patch     # 0.1.2 -> 0.1.3: fixes
scripts/release minor     # 0.1.2 -> 0.2.0: new features
scripts/release major     # 0.1.2 -> 1.0.0: breaking changes
scripts/release 0.4.0     # an exact X.Y.Z, newer than the current version
```

Before changing anything, it checks that:

- you're on `main`, with no uncommitted changes;
- `main` is the same commit as `origin/main` (it fetches first);
- the new version is newer than the current one, and its tag doesn't exist
  locally or on GitHub;
- `make check` passes.

If any check fails, it stops with the reason and nothing has changed. Then
it sets the version with `uv version` (which updates `pyproject.toml` and
`uv.lock`), commits both as `release v<version>`, and tags that commit.

**3. Confirm the push.** The script asks before pushing; answer `y` to push
`main` and the tag together (`git push --atomic`: both or neither). Any
other answer leaves the commit and tag on your machine only, and the script
prints the commands to push them later or to undo them.

**4. Try the release** as a user would, in a scratch directory:

```bash
uvx --from 'git+https://github.com/samfeast/ai-project-template@v<version>' \
    ai-project-template create-project scratch_proj
cd scratch_proj && make check
```

Releases can't be changed once projects use them: never move or delete a
pushed tag; if a release is broken, release a new version instead. As a
backstop, the `.githooks/pre-push` hook refuses to push a `v*` tag whose
commit doesn't have that version in `pyproject.toml`.

v0.0.3 is such a broken release: it was tagged without bumping the version,
so its projects pin v0.0.2, which can't be installed.
