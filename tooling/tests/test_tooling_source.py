import tomllib
from pathlib import Path

from tooling.codegen.tooling_source import DISTRIBUTION, tooling_source

_PYPROJECT = Path(__file__).resolve().parents[1] / "pyproject.toml"


def test_tooling_source_pins_the_release_tag_from_pyproject() -> None:
    project = tomllib.loads(_PYPROJECT.read_text())["project"]

    assert project["name"] == DISTRIBUTION
    assert tooling_source() == (
        f"git+{project['urls']['Repository']}@v{project['version']}#subdirectory=tooling"
    )
