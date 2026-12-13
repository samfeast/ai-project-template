from dataclasses import dataclass
from pathlib import Path

import pytest

from tooling.cli.main import _report_error, main
from tooling.codegen.tooling_release import tooling_release
from tooling.types.result import Error


def _billing_api(project_root: Path, package_name: str) -> Path:
    return project_root / "src" / package_name / "modules" / "billing" / "api.py"


def test_project_root_defaults_to_current_directory(
    project_root: Path, package_name: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(project_root)
    assert main(["create-module", "--name", "billing"]) == 0
    assert _billing_api(project_root, package_name).is_file()


def test_project_root_is_discovered_from_a_subdirectory(
    project_root: Path, package_name: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(project_root / "src" / package_name / "modules")
    assert main(["create-module", "--name", "billing"]) == 0
    assert _billing_api(project_root, package_name).is_file()


def test_discovery_stops_at_nearest_pyproject(
    project_root: Path, package_name: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    # A project inside a directory that has a pyproject.toml of its own (e.g. a
    # monorepo): the nearer one is the project
    (project_root.parent / "pyproject.toml").write_text('[project]\nname = "outer"\n')
    monkeypatch.chdir(project_root / "src")
    assert main(["create-module", "--name", "billing"]) == 0
    assert _billing_api(project_root, package_name).is_file()


def test_discovered_root_must_be_a_project(
    project_root: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    # The nearest pyproject.toml decides, even if it isn't a valid project
    # (e.g. .tooling's): no searching further up for one that is
    nested = project_root / ".tooling"
    nested.mkdir()
    (nested / "pyproject.toml").write_text('[project]\nname = "my-proj-tooling"\n')
    monkeypatch.chdir(nested)
    assert main(["create-module", "--name", "billing"]) == 1
    err = capsys.readouterr().err
    assert "Not a project root (Invalid package name 'my-proj-tooling'" in err
    assert f"): {nested}. It's the nearest directory with a pyproject.toml" in err
    assert "pass --project-root" in err


def test_discovered_non_project_suggests_project_root(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    # e.g. running the CLI from tooling's own repository, whose pyproject.toml
    # isn't a project's: the error says which directory was taken as the root
    # and how to name another, rather than only what's wrong with it
    (tmp_path / "pyproject.toml").write_text(
        '[project]\nname = "tool"\n\n[tool.uv.build-backend]\nmodule-name = "tool"\n'
    )
    (tmp_path / "src").mkdir()
    monkeypatch.chdir(tmp_path / "src")
    assert main(["create-module", "--name", "billing"]) == 1
    err = capsys.readouterr().err
    assert err.startswith("ai-project-template: error: Not a project root (")
    assert f"from {tmp_path / 'src'} upwards" in err
    assert "pass --project-root" in err


def test_explicit_non_project_has_no_discovery_hint(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "pyproject.toml").write_text("[project]\n")
    assert main(["--project-root", str(tmp_path), "create-module", "--name", "billing"]) == 1
    err = capsys.readouterr().err
    assert "Not a project root (Missing [project] name" in err
    assert "nearest" not in err


def test_outside_any_project_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(tmp_path)
    assert main(["create-module", "--name", "billing"]) == 1
    assert "Not inside a project" in capsys.readouterr().err


def test_explicit_project_root_is_not_searched_upwards(
    project_root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    src = project_root / "src"
    assert main(["--project-root", str(src), "create-module", "--name", "billing"]) == 1
    assert "Not a project root" in capsys.readouterr().err


def test_invalid_project_root_fails(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--project-root", str(tmp_path), "create-module", "--name", "billing"]) == 1
    assert "Not a project root" in capsys.readouterr().err


def test_create_module_via_cli(project_root: Path, package_name: str) -> None:
    assert main(["--project-root", str(project_root), "create-module", "--name", "billing"]) == 0
    assert (project_root / "src" / package_name / "modules" / "billing" / "api.py").is_file()


def test_command_error_is_reported(project_root: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--project-root", str(project_root), "create-module", "--name", "Bad-Name"]) == 1
    err = capsys.readouterr().err
    assert err.startswith("ai-project-template: error: Invalid module name 'Bad-Name'")
    assert "Traceback" not in err


def test_error_metadata_is_reported(capsys: pytest.CaptureFixture[str]) -> None:
    @dataclass(frozen=True, kw_only=True)
    class CodedError(Error):
        error_code: str

    assert _report_error(CodedError(error_message="boom", error_code="E001")) == 1
    assert capsys.readouterr().err == "ai-project-template: error: boom (error_code='E001')\n"


def test_version_is_the_release(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exit_info:
        main(["--version"])
    assert exit_info.value.code == 0
    assert capsys.readouterr().out == f"ai-project-template {tooling_release().version}\n"
