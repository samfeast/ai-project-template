import tomllib
from pathlib import Path

_PYPROJECT = Path(__file__).resolve().parents[1] / "pyproject.toml"


def test_every_direct_dependency_is_pinned_exactly() -> None:
    # A release is installed without this repo's uv.lock, so only exact pins
    # in pyproject.toml make every project on it run the same tools.
    # Transitive dependencies are left to their parents' ranges.
    requirements = tomllib.loads(_PYPROJECT.read_text())["project"]["dependencies"]

    unpinned = [r for r in requirements if "==" not in r.split(";")[0]]

    assert unpinned == [], f"pin these exactly (name==version): {unpinned}"
