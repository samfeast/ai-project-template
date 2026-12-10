import re
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from tooling.types.errors import ValidationError
from tooling.types.result import Ok, Result, is_error, unwrap_ok
from tooling.utils import validate_module_name, validate_package_name

_IGNORED_DIRS = frozenset({"__pycache__"})


# Tooling doesn't rely on a project being in a specific place on disk, instead
# the caller must provide the path to the project. Nor does it rely on the
# project's package name: like the build backend (uv_build), it derives it from
# the project's pyproject.toml. Construct via resolve_project_layout, which
# validates both (create_project builds one directly, before the project exists).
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


def resolve_project_layout(project_root: Path) -> Result[ProjectLayout, ValidationError]:
    root = project_root.resolve()

    pyproject_path = root / "pyproject.toml"
    if not pyproject_path.is_file():
        return ValidationError(error_message=f"Not a project root (no pyproject.toml): {root}")

    try:
        pyproject = tomllib.loads(pyproject_path.read_text())
    except tomllib.TOMLDecodeError as e:
        return ValidationError(error_message=f"Invalid TOML in {pyproject_path}: {e}")

    package_name_res = package_name_from_pyproject(pyproject)
    if is_error(package_name_res):
        return ValidationError(
            error_message=f"{package_name_res.error_message} (in {pyproject_path})"
        )

    layout = ProjectLayout(root=root, package_name=unwrap_ok(package_name_res))

    res = _validate_project_layout(layout)
    if is_error(res):
        return res

    return Ok(layout)


def package_name_from_pyproject(pyproject: dict[str, Any]) -> Result[str, ValidationError]:
    # Derive the project's import package name the same way uv_build does
    module_name = (
        pyproject.get("tool", {}).get("uv", {}).get("build-backend", {}).get("module-name")
    )
    if module_name is not None:
        if not isinstance(module_name, str):
            return ValidationError(
                error_message="[tool.uv.build-backend] module-name must be a string"
            )
        if "." in module_name:
            return ValidationError(
                error_message=f"[tool.uv.build-backend] module-name {module_name!r} is dotted: "
                "namespace packages are not supported"
            )
        package_name = module_name
    else:
        project_name = pyproject.get("project", {}).get("name")
        if not isinstance(project_name, str):
            return ValidationError(error_message="Missing [project] name")
        package_name = re.sub(r"[-_.]+", "_", project_name).lower()

    res = validate_package_name(package_name)
    if is_error(res):
        return res

    return Ok(package_name)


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
