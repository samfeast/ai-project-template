import os
import subprocess
import tomllib
from pathlib import Path

import pytest

from tooling.cli.main import main
from tooling.codegen import render as render_mod
from tooling.codegen.create_module import create_module
from tooling.codegen.create_project import create_project
from tooling.codegen.project_structure import MODULES_FILES, PACKAGE_FILES, ROOT_FILES
from tooling.codegen.tooling_release import tooling_release
from tooling.project_layout import ProjectLayout, resolve_project_layout
from tooling.types.result import is_error, is_ok, unwrap_ok


def _files(root: Path) -> set[str]:
    return {str(p.relative_to(root)) for p in root.rglob("*") if p.is_file()}


def test_generates_project(tmp_path: Path, package_name: str) -> None:
    root = tmp_path / "project_dir"

    assert is_ok(create_project(root, package_name))

    assert _files(root) == {
        "pyproject.toml",
        "README.md",
        ".python-version",
        ".gitignore",
        "Makefile",
        "ruff.toml",
        "ty.toml",
        ".githooks/pre-commit",
        f"src/{package_name}/__init__.py",
        f"src/{package_name}/main.py",
        f"src/{package_name}/modules/__init__.py",
    }
    # Templates and ProjectLayout must agree: what create-project generates is
    # exactly what resolve_project_layout accepts as this project
    layout = resolve_project_layout(root)
    assert is_ok(layout)
    assert unwrap_ok(layout) == ProjectLayout(root=root.resolve(), package_name=package_name)


def test_pyproject_names_package_and_console_script(tmp_path: Path, package_name: str) -> None:
    root = tmp_path / "project_dir"

    assert is_ok(create_project(root, package_name))

    pyproject = tomllib.loads((root / "pyproject.toml").read_text())
    assert pyproject["project"]["name"] == package_name
    assert pyproject["project"]["scripts"] == {"app": f"{package_name}.main:main"}
    assert "authors" not in pyproject["project"]


def test_git_hook_is_executable(tmp_path: Path, package_name: str) -> None:
    root = tmp_path / "project_dir"

    assert is_ok(create_project(root, package_name))

    assert os.access(root / ".githooks" / "pre-commit", os.X_OK)
    assert not os.access(root / "pyproject.toml", os.X_OK)


def test_all_templates_receive_package_name(
    tmp_path: Path, package_name: str, render_calls: dict[str, dict[str, str]]
) -> None:
    assert is_ok(create_project(tmp_path / "project_dir", package_name))

    templates = {f.template for f in (*ROOT_FILES, *PACKAGE_FILES, *MODULES_FILES)}
    assert render_calls.keys() == templates
    release = tooling_release()
    expected = {
        "PACKAGE_NAME": package_name,
        "TOOLING_REPOSITORY": release.repository,
        "TOOLING_VERSION": release.version,
    }
    assert all(v == expected for v in render_calls.values())


def _make_variable(root: Path, tmp_path: Path, name: str) -> str:
    # Ask make for the value it actually sees, rather than matching the
    # Makefile's text: make cuts a line at an unescaped #, so the text can be
    # right while the value is broken. A second makefile adds a target that
    # prints it (--eval would be simpler, but macOS's make 3.81 lacks it).
    printer = tmp_path / "print.mk"
    printer.write_text(f"print-variable:\n\t@:$(info $({name}))\n")
    return subprocess.run(
        ["make", "-s", "-f", "Makefile", "-f", str(printer), "print-variable"],
        cwd=root,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.removesuffix("\n")


def test_makefile_pins_this_release_of_tooling(tmp_path: Path, package_name: str) -> None:
    root = tmp_path / "project_dir"
    assert is_ok(create_project(root, package_name))

    release = tooling_release()
    assert _make_variable(root, tmp_path, "TOOLING_VERSION") == release.version
    assert _make_variable(root, tmp_path, "TOOLING") == f"uvx --from '{release.source}'"


def test_reports_written_paths_relative_to_project_root(
    tmp_path: Path, package_name: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert is_ok(create_project(tmp_path / "project_dir", package_name))

    out = capsys.readouterr().out
    assert "Writing to pyproject.toml\n" in out
    assert f"Writing to src/{package_name}/modules/__init__.py\n" in out


def test_modules_can_be_created_in_generated_project(tmp_path: Path, package_name: str) -> None:
    root = tmp_path / "project_dir"
    assert is_ok(create_project(root, package_name))

    layout = resolve_project_layout(root)
    assert is_ok(layout)
    assert is_ok(create_module(unwrap_ok(layout), "billing"))
    assert (root / "src" / package_name / "modules" / "billing" / "api.py").is_file()


def test_package_name_defaults_to_directory_name(tmp_path: Path, package_name: str) -> None:
    root = tmp_path / package_name

    assert is_ok(create_project(root, None))

    layout = resolve_project_layout(root)
    assert is_ok(layout)
    assert unwrap_ok(layout).package_name == package_name


def test_invalid_directory_name_suggests_name_option(tmp_path: Path) -> None:
    res = create_project(tmp_path / "My-Proj", None)

    assert is_error(res)
    assert "Invalid package name 'My-Proj'" in res.error_message
    assert "--name" in res.error_message
    assert not (tmp_path / "My-Proj").exists()


@pytest.mark.parametrize("bad_name", ["My-Proj", "class", "1proj", ""])
def test_rejects_invalid_name(tmp_path: Path, bad_name: str) -> None:
    res = create_project(tmp_path / "project_dir", bad_name)

    assert is_error(res)
    assert "Invalid package name" in res.error_message
    assert not (tmp_path / "project_dir").exists()


def test_refuses_existing_directory(tmp_path: Path, package_name: str) -> None:
    root = tmp_path / "project_dir"
    root.mkdir()

    res = create_project(root, package_name)

    assert is_error(res)
    assert "Refusing to overwrite" in res.error_message
    assert "delete it first" in res.error_message
    assert _files(root) == set()


def test_refuses_existing_project(tmp_path: Path, package_name: str) -> None:
    root = tmp_path / "project_dir"
    assert is_ok(create_project(root, package_name))
    main_py = root / "src" / package_name / "main.py"
    main_py.write_text("keep me\n")

    assert is_error(create_project(root, package_name))
    assert main_py.read_text() == "keep me\n"


def test_template_error_writes_nothing(
    tmp_path: Path, package_name: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    def broken_render(*_args: object, **_kwargs: object) -> str:
        raise RuntimeError("template failed")

    monkeypatch.setattr(render_mod.TemplateRenderer, "render", broken_render)

    with pytest.raises(RuntimeError):
        create_project(tmp_path / "project_dir", package_name)
    assert not (tmp_path / "project_dir").exists()


def test_creates_missing_parent_directories(tmp_path: Path, package_name: str) -> None:
    root = tmp_path / "nested" / "project_dir"
    assert is_ok(create_project(root, package_name))
    assert (root / "pyproject.toml").is_file()


def test_create_project_via_cli(tmp_path: Path, package_name: str) -> None:
    root = tmp_path / "project_dir"
    assert main(["--project-root", str(root), "create-project", "--name", package_name]) == 0
    assert (root / "src" / package_name / "main.py").is_file()


def test_cli_name_defaults_to_directory_name(tmp_path: Path) -> None:
    root = tmp_path / "my_proj"
    assert main(["--project-root", str(root), "create-project"]) == 0
    assert (root / "src" / "my_proj" / "main.py").is_file()


def test_cli_reports_existing_directory(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--project-root", str(tmp_path), "create-project", "--name", "x"]) == 1
    assert "Refusing to overwrite" in capsys.readouterr().err
