import shutil
import subprocess
from pathlib import Path

from tooling.types.result import Error, Ok, Result

# Hooks are enabled per clone, so create-project enables them in the
# repository it creates, and `make setup` does it in every later clone
_ENABLE_HOOKS = "make setup"


def init_git(root: Path) -> Result[None, Error]:
    """Make the new project at root a git repository with its hooks enabled.

    Skipped, with a note, if git isn't installed or root is already inside a
    git repository (e.g. a monorepo): there, core.hooksPath would apply to
    the whole repository, which isn't the project's to change.
    """
    if shutil.which("git") is None:
        print(f"\ngit not found: skipped `git init`. Run it, then `{_ENABLE_HOOKS}`.")
        return Ok(None)

    if _git(root, "rev-parse", "--is-inside-work-tree").returncode == 0:
        print(
            "\nInside an existing git repository: skipped `git init` and didn't "
            "enable the project's hooks."
        )
        return Ok(None)

    for args in (("init", "--quiet"), ("config", "core.hooksPath", ".githooks")):
        res = _git(root, *args)
        if res.returncode != 0:
            return Error(
                error_message=f"`git {' '.join(args)}` failed: {res.stderr.strip()}. "
                f"The project's files were created: run `git init` and "
                f"`{_ENABLE_HOOKS}` in it yourself"
            )

    print("\nInitialised a git repository, with the project's hooks enabled.")
    return Ok(None)


def _git(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(root), *args], capture_output=True, text=True, check=False
    )
