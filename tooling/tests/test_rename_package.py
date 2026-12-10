from pathlib import Path

import pytest

from tooling.app_layout import AppLayout, resolve_app_layout
from tooling.cli.main import main
from tooling.codegen.create_module import create_module
from tooling.refactor.rename_package import rename_package
from tooling.types.result import is_error, is_ok, unwrap_ok

NEW_NAME = "renamed"

PYPROJECT = """\
# top comment
[project]
name = "{name}"
version = "0.1.0"
dependencies = []  # keep me

[project.scripts]
app = "{package}.main:main"
nested = "{package}.cli.run:go"
other = "{package}_tools.cli:main"
"""


@pytest.fixture
def pyproject(app_root: Path, package_name: str) -> Path:
    path = app_root / "pyproject.toml"
    path.write_text(PYPROJECT.format(name=package_name, package=package_name))
    return path


def _resolve(app_root: Path) -> AppLayout:
    res = resolve_app_layout(app_root)
    assert is_ok(res)
    return unwrap_ok(res)


def _snapshot(root: Path) -> dict[str, str]:
    return {str(p.relative_to(root)): p.read_text() for p in root.rglob("*") if p.is_file()}


def test_renames_package_dir_and_pyproject(
    app_root: Path, pyproject: Path, package_name: str
) -> None:
    (app_root / "src" / package_name / "main.py").write_text("def main() -> None: ...\n")

    assert is_ok(rename_package(_resolve(app_root), NEW_NAME))

    assert not (app_root / "src" / package_name).exists()
    assert (app_root / "src" / NEW_NAME / "main.py").is_file()
    assert pyproject.read_text() == PYPROJECT.format(name=NEW_NAME, package=NEW_NAME).replace(
        f'"{NEW_NAME}_tools.cli:main"', f'"{package_name}_tools.cli:main"'
    )
    assert _resolve(app_root).package_name == NEW_NAME


def test_keeps_script_names_and_unrelated_scripts(
    app_root: Path, pyproject: Path, package_name: str
) -> None:
    assert is_ok(rename_package(_resolve(app_root), NEW_NAME))

    text = pyproject.read_text()
    assert f'app = "{NEW_NAME}.main:main"' in text
    assert f'nested = "{NEW_NAME}.cli.run:go"' in text
    # Same prefix but a different package: untouched
    assert f'other = "{package_name}_tools.cli:main"' in text


def test_updates_module_name_override_instead_of_project_name(
    app_root: Path, package_name: str
) -> None:
    pyproject = app_root / "pyproject.toml"
    pyproject.write_text(
        f'[project]\nname = "Distribution-Name"\n\n'
        f'[tool.uv.build-backend]\nmodule-name = "{package_name}"\n'
    )

    assert is_ok(rename_package(_resolve(app_root), NEW_NAME))

    text = pyproject.read_text()
    assert 'name = "Distribution-Name"' in text
    assert f'module-name = "{NEW_NAME}"' in text
    assert _resolve(app_root).package_name == NEW_NAME


def test_allows_rename_with_modules_that_do_not_import_the_package(
    app_root: Path, pyproject: Path
) -> None:
    assert is_ok(create_module(_resolve(app_root), "billing"))
    billing = app_root / "src" / NEW_NAME / "modules" / "billing"

    assert is_ok(rename_package(_resolve(app_root), NEW_NAME))
    assert (billing / "api.py").is_file()


@pytest.mark.parametrize(
    "source",
    [
        "import {package}\n",
        "import {package}.modules.billing.api as billing\n",
        "from {package}.modules.billing.api import charge\n",
        "from {package} import main\n",
        "def f() -> None:\n    from {package}.main import main\n",
    ],
)
def test_refuses_when_package_imports_itself(
    app_root: Path, pyproject: Path, package_name: str, source: str
) -> None:
    (app_root / "src" / package_name / "main.py").write_text(source.format(package=package_name))
    before = _snapshot(app_root)

    res = rename_package(_resolve(app_root), NEW_NAME)

    assert is_error(res)
    assert f"src/{package_name}/main.py" in res.error_message
    assert _snapshot(app_root) == before


@pytest.mark.parametrize(
    "source",
    [
        "from . import modules\n",
        "from .modules import billing\n",
        "import {package}_tools\n",
        "from {package}_tools.cli import main\n",
        "x = '{package}.main'\n",
    ],
)
def test_ignores_non_self_imports(
    app_root: Path, pyproject: Path, package_name: str, source: str
) -> None:
    (app_root / "src" / package_name / "main.py").write_text(source.format(package=package_name))
    assert is_ok(rename_package(_resolve(app_root), NEW_NAME))


def test_refuses_unparseable_python(app_root: Path, pyproject: Path, package_name: str) -> None:
    (app_root / "src" / package_name / "main.py").write_text("def (:\n")
    before = _snapshot(app_root)

    res = rename_package(_resolve(app_root), NEW_NAME)

    assert is_error(res)
    assert "syntax error" in res.error_message
    assert _snapshot(app_root) == before


@pytest.mark.parametrize("bad_name", ["My-Proj", "class", "1proj", ""])
def test_rejects_invalid_name(app_root: Path, pyproject: Path, bad_name: str) -> None:
    before = _snapshot(app_root)
    res = rename_package(_resolve(app_root), bad_name)
    assert is_error(res)
    assert "Invalid package name" in res.error_message
    assert _snapshot(app_root) == before


def test_rejects_same_name(app_root: Path, pyproject: Path, package_name: str) -> None:
    res = rename_package(_resolve(app_root), package_name)
    assert is_error(res)
    assert "already named" in res.error_message


def test_refuses_to_overwrite_existing_target(app_root: Path, pyproject: Path) -> None:
    (app_root / "src" / NEW_NAME).mkdir()
    before = _snapshot(app_root)

    res = rename_package(_resolve(app_root), NEW_NAME)

    assert is_error(res)
    assert "Refusing to overwrite" in res.error_message
    assert _snapshot(app_root) == before


def test_restores_pyproject_if_move_fails(
    app_root: Path, pyproject: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    before = _snapshot(app_root)

    def failing_rename(self: Path, target: Path) -> Path:
        raise OSError("disk on fire")

    monkeypatch.setattr(Path, "rename", failing_rename)
    res = rename_package(_resolve(app_root), NEW_NAME)

    assert is_error(res)
    assert "disk on fire" in res.error_message
    assert _snapshot(app_root) == before


def test_rename_via_cli(app_root: Path, pyproject: Path) -> None:
    assert main(["--app-root", str(app_root), "rename-package", "--name", NEW_NAME]) == 0
    assert _resolve(app_root).package_name == NEW_NAME
