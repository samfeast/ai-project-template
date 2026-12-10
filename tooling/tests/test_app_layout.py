from pathlib import Path

import pytest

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


def test_module_names_lists_only_directories_sorted(app_root: Path) -> None:
    layout = resolve_app_layout(app_root)
    assert is_ok(layout)
    modules = unwrap_ok(layout).modules_path
    for name in ["zeta", "billing", "mid", "accounts"]:
        (modules / name).mkdir()
    (modules / "__init__.py").write_text("")
    names = unwrap_ok(layout).module_names()
    assert is_ok(names)
    assert unwrap_ok(names) == ["accounts", "billing", "mid", "zeta"]


def test_module_names_ignores_cache_and_hidden_dirs(app_root: Path) -> None:
    layout = resolve_app_layout(app_root)
    assert is_ok(layout)
    modules = unwrap_ok(layout).modules_path
    for name in ["billing", "__pycache__", ".mypy_cache"]:
        (modules / name).mkdir()
    names = unwrap_ok(layout).module_names()
    assert is_ok(names)
    assert unwrap_ok(names) == ["billing"]


@pytest.mark.parametrize("bad_name", ["Invoices", "has-dash", "class", "_private"])
def test_module_names_reports_invalid_names(app_root: Path, bad_name: str) -> None:
    layout = resolve_app_layout(app_root)
    assert is_ok(layout)
    modules = unwrap_ok(layout).modules_path
    for name in ["billing", bad_name]:
        (modules / name).mkdir()
    names = unwrap_ok(layout).module_names()
    assert is_error(names)
    assert repr(bad_name) in names.error_message


def test_module_names_reports_every_invalid_name(app_root: Path) -> None:
    layout = resolve_app_layout(app_root)
    assert is_ok(layout)
    modules = unwrap_ok(layout).modules_path
    for name in ["Invoices", "has-dash"]:
        (modules / name).mkdir()
    names = unwrap_ok(layout).module_names()
    assert is_error(names)
    assert "'Invoices'" in names.error_message
    assert "'has-dash'" in names.error_message
