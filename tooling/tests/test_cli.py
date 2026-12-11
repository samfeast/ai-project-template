from dataclasses import dataclass
from pathlib import Path

import pytest

from tooling.cli.main import _report_error, main
from tooling.types.result import Error


def test_project_root_defaults_to_current_directory(
    project_root: Path, package_name: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(project_root)
    assert main(["create-module", "--name", "billing"]) == 0
    assert (project_root / "src" / package_name / "modules" / "billing" / "api.py").is_file()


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
