from dataclasses import dataclass
from pathlib import Path

from tooling.types.errors import ValidationError
from tooling.types.result import Ok, Result, is_error
from tooling.utils import validate_module_name

_IGNORED_DIRS = frozenset({"__pycache__"})


# Tooling doesn't rely on the app being in a specific place on disk, instead
# the caller must provide the path to the app, which is then validated by
# checking that it has a pyproject.toml and a modules directory
@dataclass(frozen=True)
class AppLayout:
    root: Path

    @property
    def modules_path(self) -> Path:
        return self.root / "src" / "app" / "modules"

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


def resolve_app_layout(app_root: Path) -> Result[AppLayout, ValidationError]:
    root = app_root.resolve()
    layout = AppLayout(root=root)

    res = _validate_app_layout(layout)
    if is_error(res):
        return res

    return Ok(layout)


def _validate_app_layout(layout: AppLayout) -> Result[None, ValidationError]:
    root = layout.root

    if not (layout.root / "pyproject.toml").is_file():
        return ValidationError(error_message=f"Not an app root (no pyproject.toml): {root}")

    if not layout.modules_path.is_dir():
        return ValidationError(
            error_message=f"Not an app root (missing {layout.modules_path.relative_to(root)}): "
            f"{root}"
        )

    return Ok(None)
