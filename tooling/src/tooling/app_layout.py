from dataclasses import dataclass
from pathlib import Path

from tooling.types.errors import ValidationError
from tooling.types.result import Ok, Result, is_error, is_ok
from tooling.utils import validate_module_name


# Tooling doesn't rely on the app being in a specific place on disk, instead
# the caller must provide the path to the app, which is then validated by
# checking that it has a pyproject.toml and a modules directory
@dataclass(frozen=True)
class AppLayout:
    root: Path

    @property
    def modules_path(self) -> Path:
        return self.root / "src" / "app" / "modules"

    def module_names(self) -> list[str]:
        return [
            p.name
            for p in self.modules_path.iterdir()
            if p.is_dir() and is_ok(validate_module_name(p.name))
        ]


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
