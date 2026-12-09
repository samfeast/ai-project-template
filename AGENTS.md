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
  source of truth means no drift.

### Package layout

- **Every directory under any `src/` tree contains an `__init__.py`** — no
  namespace packages, no exceptions. All contain no code (the codegen emits a
  marker docstring in module-level and module `tests/` `__init__.py` files);
  only `api.py` files carry content. This includes `app/modules/` and each
  module's `tests/` directory.
- `app/src/app/__init__.py` anchors the `app` package (needed by `uv_build`
  and the `app` console script).

### Repo structure: uv workspace

- Root `pyproject.toml` is a **virtual** workspace root (`package = false`)
  with members `app` and `tooling`. It depends on both members via
  `[tool.uv.sources]`, so a plain `uv sync` at the root provisions one
  `.venv` containing everything (no `--all-packages` flag needed).
- **One `.venv` and one `uv.lock`, at the repo root.** Per-project venvs and
  lockfiles were removed deliberately.
- **Shared lint/type config lives only in the root `pyproject.toml`**
  (`[tool.ruff]`, `[tool.ty]`). Members have no lint config of their own and
  inherit by walking up. Don't re-add config to member pyprojects.
- Where dependencies go:
  - runtime dep of app code → `app/pyproject.toml` (`cd app && uv add ...`)
  - runtime dep of tooling → `tooling/pyproject.toml`
  - repo-wide dev tools (pytest, ruff, ty, future import-linter) → root
    `[dependency-groups] dev` (`uv add --dev ...` from root)

## Commands

Run everything from the repo root (never cd into members; this keeps agent
behaviour predictable):

```bash
uv sync                          # (re)provision the single venv
uv run tooling create-module --name <name>   # scaffold a module
uv run app                       # app console script (no-op stub for now)
uv run pytest                    # tests
uv run ruff check .              # lint everything (root config applies repo-wide)
uv run ruff format .             # format
uv run ty check                  # type check
```