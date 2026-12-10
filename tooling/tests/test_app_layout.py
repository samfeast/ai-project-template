from pathlib import Path

from tooling.app_layout import resolve_app_layout
from tooling.types.result import is_error, is_ok, unwrap_ok


def test_resolves_valid_app_root(app_root: Path) -> None:
    res = resolve_app_layout(app_root)
    assert is_ok(res)
    assert unwrap_ok(res).modules_path == app_root.resolve() / "src" / "app" / "modules"


def test_rejects_dir_without_pyproject(app_root: Path) -> None:
    (app_root / "pyproject.toml").unlink()
    assert is_error(resolve_app_layout(app_root))


def test_rejects_dir_without_modules_package(tmp_path: Path) -> None:
    (tmp_path / "pyproject.toml").write_text("")
    assert is_error(resolve_app_layout(tmp_path))


def test_module_names_lists_only_directories(app_root: Path) -> None:
    layout = resolve_app_layout(app_root)
    assert is_ok(layout)
    modules = unwrap_ok(layout).modules_path
    (modules / "billing").mkdir()
    (modules / "accounts").mkdir()
    (modules / "__init__.py").write_text("")
    assert unwrap_ok(layout).module_names() == ["accounts", "billing"]


def test_module_names_skips_invalid_names(app_root: Path) -> None:
    layout = resolve_app_layout(app_root)
    assert is_ok(layout)
    modules = unwrap_ok(layout).modules_path
    for name in ["billing", "__pycache__", ".mypy_cache", "Invoices", "has-dash"]:
        (modules / name).mkdir()
    assert unwrap_ok(layout).module_names() == ["billing"]
