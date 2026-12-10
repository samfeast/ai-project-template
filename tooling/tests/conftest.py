from pathlib import Path

import pytest


@pytest.fixture
def app_root(tmp_path: Path) -> Path:
    root = tmp_path / "app"
    (root / "src" / "app" / "modules").mkdir(parents=True)
    (root / "pyproject.toml").write_text("")
    return root
