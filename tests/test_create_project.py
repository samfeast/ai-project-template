import os
import subprocess
import tomllib
from pathlib import Path

import pytest

from tooling.cli.main import main
from tooling.codegen import init_git as init_git_mod
from tooling.codegen import render as render_mod
from tooling.codegen.create_module import create_module
from tooling.codegen.create_project import create_project
from tooling.codegen.project_structure import MODULES_FILES, PACKAGE_FILES, ROOT_FILES
from tooling.codegen.tooling_release import tooling_release
from tooling.project_layout import ProjectLayout, resolve_project_layout
from tooling.types.result import is_error, is_ok, unwrap_ok


def _files(root: Path) -> set[str]:
    paths = (p.relative_to(root) for p in root.rglob("*") if p.is_file())
    return {str(p) for p in paths if p.parts[0] != ".git"}


def _git_config(root: Path, key: str) -> str:
    return subprocess.run(
        ["git", "-C", str(root), "config", "--local", "--default", "", key],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()


def test_generates_project(tmp_path: Path, package_name: str) -> None:
    root = tmp_path / "project_dir"

    assert is_ok(create_project(root, package_name))

    assert _files(root) == {
        "pyproject.toml",
        "README.md",
        ".python-version",
        ".tooling/pyproject.toml",
        ".tooling/.python-version",
        "tooling",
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


def test_scripts_are_executable(tmp_path: Path, package_name: str) -> None:
    root = tmp_path / "project_dir"

    assert is_ok(create_project(root, package_name))

    assert os.access(root / ".githooks" / "pre-commit", os.X_OK)
    assert os.access(root / "tooling", os.X_OK)
    assert not os.access(root / "pyproject.toml", os.X_OK)


def test_all_templates_receive_package_name(
    tmp_path: Path, package_name: str, render_calls: dict[str, dict[str, str]]
) -> None:
    assert is_ok(create_project(tmp_path / "project_dir", package_name))

    templates = {f.template for f in (*ROOT_FILES, *PACKAGE_FILES, *MODULES_FILES)}
    assert render_calls.keys() == templates
    expected = {"PACKAGE_NAME": package_name, "TOOLING_SOURCE": tooling_release().source}
    assert all(v == expected for v in render_calls.values())


def _make_variable(root: Path, tmp_path: Path, name: str, env: dict[str, str] | None = None) -> str:
    # Ask make for the value it actually sees, rather than matching the
    # Makefile's text: make cuts a line at an unescaped #, so the text can be
    # right while the value is broken. A second makefile adds a target that
    # prints it (--eval would be simpler, but macOS's make 3.81 lacks it).
    printer = tmp_path / "print.mk"
    printer.write_text(f"print-variable:\n\t@:$(info $({name}))\n")
    return subprocess.run(
        ["make", "-s", "-f", "Makefile", "-f", str(printer), "print-variable"],
        cwd=root,
        env={**os.environ, **(env or {})},
        capture_output=True,
        text=True,
        check=True,
    ).stdout.removesuffix("\n")


def test_tooling_environment_pins_this_release(tmp_path: Path, package_name: str) -> None:
    root = tmp_path / "project_dir"
    assert is_ok(create_project(root, package_name))

    pyproject = tomllib.loads((root / ".tooling" / "pyproject.toml").read_text())
    assert pyproject["project"]["dependencies"] == [
        f"ai-project-template @ {tooling_release().source}"
    ]
    # Only an environment to run tooling in, never a package of the project's
    assert pyproject["tool"]["uv"]["package"] is False


def test_tooling_runs_on_the_python_it_is_developed_on(tmp_path: Path, package_name: str) -> None:
    # Tooling's tests run on this repo's .python-version, so every project
    # runs tooling on it too, whatever Python the project itself uses
    root = tmp_path / "project_dir"
    assert is_ok(create_project(root, package_name))

    repo_python = (Path(__file__).resolve().parents[1] / ".python-version").read_text()
    assert (root / ".tooling" / ".python-version").read_text() == repo_python


def test_makefile_runs_tooling_in_its_own_environment(tmp_path: Path, package_name: str) -> None:
    root = tmp_path / "project_dir"
    assert is_ok(create_project(root, package_name))

    assert _make_variable(root, tmp_path, "TOOLING") == "uv run --project .tooling"


def _run_tooling_script(
    root: Path, tmp_path: Path, cwd: Path, env: dict[str, str] | None = None
) -> list[str]:
    # A stand-in uv that prints its arguments, one per line, so the test sees
    # exactly what the script would run without installing anything
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir(exist_ok=True)
    uv = bin_dir / "uv"
    uv.write_text('#!/usr/bin/env bash\nprintf "%s\\n" "$@"\n')
    uv.chmod(0o755)
    path = f"{bin_dir}{os.pathsep}{os.environ['PATH']}"
    out = subprocess.run(
        [str(root / "tooling"), "create-module", "--name", "billing"],
        cwd=cwd,
        env={**os.environ, "PATH": path, **(env or {})},
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    return out.splitlines()


def test_tooling_script_runs_pinned_cli_on_project(tmp_path: Path, package_name: str) -> None:
    root = tmp_path / "project_dir"
    assert is_ok(create_project(root, package_name))

    # From a subdirectory: the script still targets the project root
    args = _run_tooling_script(root, tmp_path, cwd=root / "src")

    assert args == [
        "run",
        "--project",
        str(root.resolve() / ".tooling"),
        "ai-project-template",
        "--project-root",
        str(root.resolve()),
        "create-module",
        "--name",
        "billing",
    ]


def test_tooling_variable_overrides_make_and_script(tmp_path: Path, package_name: str) -> None:
    # One override for both front doors, e.g. to try a working copy of tooling
    root = tmp_path / "project_dir"
    assert is_ok(create_project(root, package_name))
    env = {"TOOLING": "uv run --project /path/to/tooling"}

    assert _make_variable(root, tmp_path, "TOOLING", env) == env["TOOLING"]
    assert _run_tooling_script(root, tmp_path, cwd=root, env=env)[:3] == [
        "run",
        "--project",
        "/path/to/tooling",
    ]


def test_initialises_git_repository_with_hooks_enabled(tmp_path: Path, package_name: str) -> None:
    root = tmp_path / "project_dir"
    assert is_ok(create_project(root, package_name))

    assert (root / ".git").is_dir()
    assert _git_config(root, "core.hooksPath") == ".githooks"


def test_make_setup_enables_hooks(tmp_path: Path, package_name: str) -> None:
    root = tmp_path / "project_dir"
    assert is_ok(create_project(root, package_name))
    subprocess.run(["git", "-C", str(root), "config", "--unset", "core.hooksPath"], check=True)

    subprocess.run(["make", "-s", "setup"], cwd=root, check=True)

    assert _git_config(root, "core.hooksPath") == ".githooks"


def test_skips_git_inside_existing_repository(tmp_path: Path, package_name: str) -> None:
    outer = tmp_path / "outer"
    outer.mkdir()
    subprocess.run(["git", "init", "--quiet", str(outer)], check=True)
    root = outer / "project_dir"

    assert is_ok(create_project(root, package_name))

    assert not (root / ".git").exists()
    assert _git_config(outer, "core.hooksPath") == ""


def test_skips_git_when_not_installed(
    tmp_path: Path, package_name: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(init_git_mod.shutil, "which", lambda _name: None)
    root = tmp_path / "project_dir"

    assert is_ok(create_project(root, package_name))

    assert not (root / ".git").exists()
    assert (root / "pyproject.toml").is_file()


def test_reports_failed_git_command(
    tmp_path: Path, package_name: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    def failing_git(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
        returncode = 1 if args[0] in ("rev-parse", "init") else 0
        return subprocess.CompletedProcess(args, returncode, stdout="", stderr="boom")

    monkeypatch.setattr(init_git_mod, "_git", failing_git)

    res = create_project(tmp_path / "project_dir", package_name)

    assert is_error(res)
    assert "`git init --quiet` failed: boom" in res.error_message
    assert "make setup" in res.error_message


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
    assert main(["create-project", str(root), "--name", package_name]) == 0
    assert (root / "src" / package_name / "main.py").is_file()


def test_cli_path_is_relative_to_current_directory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    assert main(["create-project", "my_proj"]) == 0
    assert (tmp_path / "my_proj" / "src" / "my_proj" / "main.py").is_file()


def test_cli_rejects_project_root(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = tmp_path / "project_dir"
    assert main(["--project-root", str(tmp_path), "create-project", str(root)]) == 1
    assert "create-project <path>" in capsys.readouterr().err
    assert not root.exists()


def test_cli_reports_existing_directory(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["create-project", str(tmp_path), "--name", "x"]) == 1
    assert "Refusing to overwrite" in capsys.readouterr().err
