from pathlib import Path

import pytest

from tooling.cli.main import main


def test_app_root_is_required(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc:
        main(["create-module", "--name", "billing"])
    assert exc.value.code == 2
    assert "--app-root" in capsys.readouterr().err


def test_invalid_app_root_fails(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--app-root", str(tmp_path), "create-module", "--name", "billing"]) == 1
    assert "Not an app root" in capsys.readouterr().err


def test_create_module_via_cli(app_root: Path) -> None:
    assert main(["--app-root", str(app_root), "create-module", "--name", "billing"]) == 0
    assert (app_root / "src" / "app" / "modules" / "billing" / "api.py").is_file()
