import os
from pathlib import Path

import pytest

from tooling.codegen import render as render_mod
from tooling.project_layout import ProjectLayout, resolve_project_layout
from tooling.types.result import is_ok, unwrap_ok


# Every test using a project root runs once per package name, so any code that
# hardcodes a package name (e.g. "example") fails under the other
@pytest.fixture(params=["example", "my_proj"])
def package_name(request: pytest.FixtureRequest) -> str:
    name = request.param
    assert isinstance(name, str)
    return name


@pytest.fixture
def project_root(tmp_path: Path, package_name: str) -> Path:
    # Deliberately not named after the package: the two are independent
    root = tmp_path / "project_dir"
    package = root / "src" / package_name
    (package / "modules").mkdir(parents=True)
    (package / "__init__.py").write_text("")
    (root / "pyproject.toml").write_text(f'[project]\nname = "{package_name}"\n')
    return root


@pytest.fixture
def layout(project_root: Path) -> ProjectLayout:
    res = resolve_project_layout(project_root)
    assert is_ok(res)
    return unwrap_ok(res)


@pytest.fixture
def modules_path(layout: ProjectLayout) -> Path:
    return layout.modules_path


@pytest.fixture
def render_calls(monkeypatch: pytest.MonkeyPatch) -> dict[str, dict[str, str]]:
    """Record the variables each template is rendered with, keyed by template name."""
    seen: dict[str, dict[str, str]] = {}
    original = render_mod.TemplateRenderer.render

    def recording_render(
        self: render_mod.TemplateRenderer, *, template_name: str, variables: dict[str, str]
    ) -> str:
        seen[template_name] = variables
        return original(self, template_name=template_name, variables=variables)

    monkeypatch.setattr(render_mod.TemplateRenderer, "render", recording_render)
    return seen


@pytest.fixture(autouse=True)
def _isolate_from_outer_git(monkeypatch: pytest.MonkeyPatch) -> None:
    # Tests also run inside this repo's pre-commit hook, where git sets
    # variables such as GIT_INDEX_FILE: without this, git commands in the
    # tests (e.g. create-project's `git init`) could act on this repo
    for name in [n for n in os.environ if n.startswith("GIT_")]:
        monkeypatch.delenv(name)
