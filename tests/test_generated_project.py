import os
import subprocess
from pathlib import Path

from tooling.codegen.create_project import create_project
from tooling.types.result import is_ok

# The working copy of tooling, which generated projects run instead of their
# pinned release when TOOLING is set
_REPO_ROOT = Path(__file__).resolve().parents[1]


def _project_env() -> dict[str, str]:
    # Run as a user would in the project: not inside tooling's venv (which
    # `uv run pytest` activates) or this repo's `make check` (whose flags make
    # passes on to the project's make)
    outer = {"VIRTUAL_ENV", "MAKEFLAGS", "MAKELEVEL", "MFLAGS"}
    env = {k: v for k, v in os.environ.items() if k not in outer}
    return env | {"TOOLING": f"uv run --project {_REPO_ROOT}", "NO_COLOR": "1"}


def _run(root: Path, *args: str) -> None:
    res = subprocess.run(
        args, cwd=root, env=_project_env(), capture_output=True, text=True, check=False
    )
    assert res.returncode == 0, f"{' '.join(args)} failed:\n{res.stdout}{res.stderr}"


def test_generated_project_passes_its_own_checks(tmp_path: Path, package_name: str) -> None:
    # Everything the templates generate (a project and a module in it) must
    # pass the checks the project runs, with this working copy's tooling: a
    # template that broke them would otherwise only show up after a release
    root = tmp_path / "project_dir"
    assert is_ok(create_project(root, package_name))

    _run(root, "./tooling", "create-module", "--name", "billing")
    _run(root, "make", "check")
