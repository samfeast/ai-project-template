import tomllib
from pathlib import Path

from tooling.codegen.tooling_release import DISTRIBUTION, ToolingRelease, tooling_release

_PYPROJECT = Path(__file__).resolve().parents[1] / "pyproject.toml"


def test_tooling_release_is_read_from_pyproject() -> None:
    project = tomllib.loads(_PYPROJECT.read_text())["project"]

    assert project["name"] == DISTRIBUTION
    assert tooling_release() == ToolingRelease(
        repository=project["urls"]["Repository"], version=project["version"]
    )


def test_source_pins_the_release_tag() -> None:
    release = ToolingRelease(repository="https://example.com/owner/repo", version="1.2.3")

    assert release.source == "git+https://example.com/owner/repo@v1.2.3"
