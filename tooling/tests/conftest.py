from pathlib import Path

import pytest

from tooling.app_layout import AppLayout, resolve_app_layout
from tooling.types.result import is_ok, unwrap_ok


# Every test using an app root runs once per package name, so any code that
# hardcodes the default "app" package fails under "my_proj"
@pytest.fixture(params=["app", "my_proj"])
def package_name(request: pytest.FixtureRequest) -> str:
    name = request.param
    assert isinstance(name, str)
    return name


@pytest.fixture
def app_root(tmp_path: Path, package_name: str) -> Path:
    root = tmp_path / "app"
    package = root / "src" / package_name
    (package / "modules").mkdir(parents=True)
    (package / "__init__.py").write_text("")
    (root / "pyproject.toml").write_text(f'[project]\nname = "{package_name}"\n')
    return root


@pytest.fixture
def layout(app_root: Path) -> AppLayout:
    res = resolve_app_layout(app_root)
    assert is_ok(res)
    return unwrap_ok(res)


@pytest.fixture
def modules_path(layout: AppLayout) -> Path:
    return layout.modules_path
