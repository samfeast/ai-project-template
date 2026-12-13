import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from tooling.types.errors import ValidationError
from tooling.types.result import Ok, Result, is_error, unwrap_ok
from tooling.utils import validate_module_name, validate_package_name

_IGNORED_DIRS = frozenset({"__pycache__"})


# Tooling doesn't rely on a project being in a specific place on disk,
# instead the caller must provide the path to the project. It reads the
# package name from the pyproject.toml, and then validates its structure
@dataclass(frozen=True)
class ProjectLayout:
    root: Path
    package_name: str

    @property
    def package_path(self) -> Path:
        return self.root / "src" / self.package_name

    @property
    def modules_path(self) -> Path:
        return self.package_path / "modules"

    def module_names(self) -> Result[list[str], ValidationError]:
        def is_valid_path(path: Path) -> bool:
            return (
                path.is_dir() and path.name not in _IGNORED_DIRS and not path.name.startswith(".")
            )

        names = sorted(p.name for p in self.modules_path.iterdir() if is_valid_path(p))

        invalid = [res for name in names if is_error(res := validate_module_name(name))]
        if invalid:
            return ValidationError(
                error_message=f"Invalid module directories in "
                f"{self.modules_path.relative_to(self.root)} (rename or remove them): "
                + "; ".join(err.error_message for err in invalid)
            )

        return Ok(names)


def discover_project_layout(start: Path) -> Result[ProjectLayout, ValidationError]:
    """The project containing start, as uv and ruff find theirs.

    That's the nearest directory, from start upwards, with a pyproject.toml.
    Like an explicit project root, it must then be a valid project: a nearer
    pyproject.toml (e.g. .tooling's) isn't skipped in favour of one further up.
    """
    start = start.resolve()
    for directory in (start, *start.parents):
        if (directory / "pyproject.toml").is_file():
            res = resolve_project_layout(directory)
            if is_error(res):
                # Say where the root came from: run from a directory that has a
                # pyproject.toml of its own (e.g. tooling's repository), the
                # reason alone reads as if a project were broken
                return ValidationError(
                    error_message=f"{res.error_message}. It's the nearest directory with a "
                    f"pyproject.toml, from {start} upwards: run this from inside a project, "
                    "or pass --project-root"
                )
            return res

    return ValidationError(
        error_message=f"Not inside a project (no pyproject.toml in {start} or any "
        "directory above it): run this from inside one, or pass --project-root"
    )


def resolve_project_layout(project_root: Path) -> Result[ProjectLayout, ValidationError]:
    root = project_root.resolve()

    pyproject_path = root / "pyproject.toml"
    if not pyproject_path.is_file():
        return ValidationError(error_message=f"Not a project root (no pyproject.toml): {root}")

    # Every error names the root, so it's clear which directory was taken to be
    # the project: the reason alone can read as if a project were broken
    try:
        pyproject = tomllib.loads(pyproject_path.read_text())
    except tomllib.TOMLDecodeError as e:
        return ValidationError(
            error_message=f"Not a project root (invalid TOML in pyproject.toml: {e}): {root}"
        )

    package_name_res = _package_name_from_pyproject(pyproject)
    if is_error(package_name_res):
        return ValidationError(
            error_message=f"Not a project root ({package_name_res.error_message}, "
            f"in pyproject.toml): {root}"
        )

    layout = ProjectLayout(root=root, package_name=unwrap_ok(package_name_res))

    res = _validate_project_layout(layout)
    if is_error(res):
        return res

    return Ok(layout)


def _package_name_from_pyproject(pyproject: dict[str, Any]) -> Result[str, ValidationError]:
    build_backend = pyproject.get("tool", {}).get("uv", {}).get("build-backend", {})
    if "module-name" in build_backend:
        return ValidationError(
            error_message="[tool.uv.build-backend] module-name is not supported: "
            "the package name is always the [project] name"
        )

    project_name = pyproject.get("project", {}).get("name")
    if not isinstance(project_name, str):
        return ValidationError(error_message="Missing [project] name")

    res = validate_package_name(project_name)
    if is_error(res):
        return res

    return Ok(project_name)


def _validate_project_layout(layout: ProjectLayout) -> Result[None, ValidationError]:
    root = layout.root

    if not (layout.package_path / "__init__.py").is_file():
        return ValidationError(
            error_message=f"Not a project root (missing package "
            f"{(layout.package_path / '__init__.py').relative_to(root)}): {root}"
        )

    if not layout.modules_path.is_dir():
        return ValidationError(
            error_message=f"Not a project root (missing {layout.modules_path.relative_to(root)}): "
            f"{root}"
        )

    return Ok(None)
