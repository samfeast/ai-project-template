from pathlib import Path
from typing import Any

import pytest

from tooling.project_layout import (
    ProjectLayout,
    _package_name_from_pyproject,
    resolve_project_layout,
)
from tooling.types.result import is_error, is_ok, unwrap_ok

# --- resolve_project_layout ----------------------------------------------------------


def test_resolves_valid_project_root(project_root: Path, package_name: str) -> None:
    res = resolve_project_layout(project_root)
    assert is_ok(res)
    layout = unwrap_ok(res)
    assert layout.package_name == package_name
    assert layout.package_path == project_root.resolve() / "src" / package_name
    assert layout.modules_path == project_root.resolve() / "src" / package_name / "modules"


def test_rejects_dir_without_pyproject(project_root: Path) -> None:
    (project_root / "pyproject.toml").unlink()
    res = resolve_project_layout(project_root)
    assert is_error(res)
    assert "no pyproject.toml" in res.error_message


def test_rejects_invalid_toml(project_root: Path) -> None:
    (project_root / "pyproject.toml").write_text("[project\n")
    res = resolve_project_layout(project_root)
    assert is_error(res)
    assert "invalid TOML in pyproject.toml" in res.error_message


def test_rejects_pyproject_without_package_name(project_root: Path) -> None:
    (project_root / "pyproject.toml").write_text("[project]\n")
    res = resolve_project_layout(project_root)
    assert is_error(res)
    assert res.error_message.startswith("Not a project root (Missing [project] name")
    assert "pyproject.toml" in res.error_message


def test_rejects_missing_package_dir(project_root: Path) -> None:
    # pyproject names a package that doesn't exist under src/
    (project_root / "pyproject.toml").write_text('[project]\nname = "other"\n')
    res = resolve_project_layout(project_root)
    assert is_error(res)
    assert "src/other/__init__.py" in res.error_message


def test_rejects_package_dir_without_init(project_root: Path, package_name: str) -> None:
    (project_root / "src" / package_name / "__init__.py").unlink()
    assert is_error(resolve_project_layout(project_root))


def test_rejects_package_without_modules_dir(project_root: Path, package_name: str) -> None:
    (project_root / "src" / package_name / "modules").rmdir()
    res = resolve_project_layout(project_root)
    assert is_error(res)
    assert "modules" in res.error_message


def test_rejects_module_name_override(project_root: Path, package_name: str) -> None:
    (project_root / "pyproject.toml").write_text(
        f'[project]\nname = "{package_name}"\n\n'
        f'[tool.uv.build-backend]\nmodule-name = "{package_name}"\n'
    )
    res = resolve_project_layout(project_root)
    assert is_error(res)
    assert "module-name is not supported" in res.error_message


# --- _package_name_from_pyproject -------------------------------------------------


@pytest.mark.parametrize("name", ["example", "my_proj", "v2"])
def test_package_name_is_project_name(name: str) -> None:
    res = _package_name_from_pyproject({"project": {"name": name}})
    assert is_ok(res)
    assert unwrap_ok(res) == name


@pytest.mark.parametrize(
    ("pyproject", "message"),
    [
        ({}, "Missing [project] name"),
        ({"project": {"name": 1}}, "Missing [project] name"),
        # Names uv_build would normalise are rejected, not normalised
        ({"project": {"name": "my-proj"}}, "Invalid package name 'my-proj'"),
        ({"project": {"name": "My_Proj"}}, "Invalid package name 'My_Proj'"),
        ({"project": {"name": "my.proj"}}, "Invalid package name 'my.proj'"),
        ({"project": {"name": "class"}}, "reserved Python keyword"),
        ({"project": {"name": "1proj"}}, "Invalid package name"),
        (
            {"project": {"name": "x"}, "tool": {"uv": {"build-backend": {"module-name": "x"}}}},
            "module-name is not supported",
        ),
    ],
)
def test_package_name_errors(pyproject: dict[str, Any], message: str) -> None:
    res = _package_name_from_pyproject(pyproject)
    assert is_error(res)
    assert message in res.error_message


# --- module_names ----------------------------------------------------------------


def test_module_names_lists_only_directories_sorted(
    layout: ProjectLayout, modules_path: Path
) -> None:
    for name in ["zeta", "billing", "mid", "accounts"]:
        (modules_path / name).mkdir()
    (modules_path / "__init__.py").write_text("")
    names = layout.module_names()
    assert is_ok(names)
    assert unwrap_ok(names) == ["accounts", "billing", "mid", "zeta"]


def test_module_names_ignores_cache_and_hidden_dirs(
    layout: ProjectLayout, modules_path: Path
) -> None:
    for name in ["billing", "__pycache__", ".mypy_cache"]:
        (modules_path / name).mkdir()
    names = layout.module_names()
    assert is_ok(names)
    assert unwrap_ok(names) == ["billing"]


@pytest.mark.parametrize("bad_name", ["Invoices", "has-dash", "class", "_private"])
def test_module_names_reports_invalid_names(
    layout: ProjectLayout, modules_path: Path, bad_name: str
) -> None:
    for name in ["billing", bad_name]:
        (modules_path / name).mkdir()
    names = layout.module_names()
    assert is_error(names)
    assert repr(bad_name) in names.error_message


def test_module_names_reports_every_invalid_name(layout: ProjectLayout, modules_path: Path) -> None:
    for name in ["Invoices", "has-dash"]:
        (modules_path / name).mkdir()
    names = layout.module_names()
    assert is_error(names)
    assert "'Invoices'" in names.error_message
    assert "'has-dash'" in names.error_message
