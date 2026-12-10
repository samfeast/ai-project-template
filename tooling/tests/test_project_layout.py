from pathlib import Path
from typing import Any

import pytest

from tooling.project_layout import (
    ProjectLayout,
    package_name_from_pyproject,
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
    assert "Invalid TOML" in res.error_message


def test_rejects_pyproject_without_package_name(project_root: Path) -> None:
    (project_root / "pyproject.toml").write_text("[project]\n")
    res = resolve_project_layout(project_root)
    assert is_error(res)
    assert "Missing [project] name" in res.error_message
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


def test_resolves_module_name_override(project_root: Path, package_name: str) -> None:
    (project_root / "pyproject.toml").write_text(
        f'[project]\nname = "something-else"\n\n'
        f'[tool.uv.build-backend]\nmodule-name = "{package_name}"\n'
    )
    res = resolve_project_layout(project_root)
    assert is_ok(res)
    assert unwrap_ok(res).package_name == package_name


# --- package_name_from_pyproject -------------------------------------------------


@pytest.mark.parametrize(
    ("project_name", "expected"),
    [
        ("app", "app"),
        ("my_proj", "my_proj"),
        ("my-proj", "my_proj"),
        ("My-Proj", "my_proj"),
        ("my.proj", "my_proj"),
        ("my--proj", "my_proj"),
    ],
)
def test_package_name_is_normalised_project_name(project_name: str, expected: str) -> None:
    res = package_name_from_pyproject({"project": {"name": project_name}})
    assert is_ok(res)
    assert unwrap_ok(res) == expected


def test_module_name_takes_precedence_over_project_name() -> None:
    pyproject = {
        "project": {"name": "app"},
        "tool": {"uv": {"build-backend": {"module-name": "x"}}},
    }
    res = package_name_from_pyproject(pyproject)
    assert is_ok(res)
    assert unwrap_ok(res) == "x"


@pytest.mark.parametrize(
    ("pyproject", "message"),
    [
        ({}, "Missing [project] name"),
        ({"project": {"name": 1}}, "Missing [project] name"),
        ({"tool": {"uv": {"build-backend": {"module-name": 1}}}}, "must be a string"),
        ({"tool": {"uv": {"build-backend": {"module-name": "a.b"}}}}, "dotted"),
        ({"tool": {"uv": {"build-backend": {"module-name": "MyProj"}}}}, "Invalid package name"),
        ({"project": {"name": "class"}}, "reserved Python keyword"),
        ({"project": {"name": "1proj"}}, "Invalid package name"),
    ],
)
def test_package_name_errors(pyproject: dict[str, Any], message: str) -> None:
    res = package_name_from_pyproject(pyproject)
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
