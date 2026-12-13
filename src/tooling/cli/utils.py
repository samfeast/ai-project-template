import argparse
from pathlib import Path
from typing import Protocol

from tooling.project_layout import (
    ProjectLayout,
    discover_project_layout,
    resolve_project_layout,
)
from tooling.types.errors import ValidationError
from tooling.types.result import Result


class SubparserRegistry(Protocol):
    def add_parser(
        self,
        name: str,
        **kwargs,
    ) -> argparse.ArgumentParser: ...


def project_layout(project_root: Path | None) -> Result[ProjectLayout, ValidationError]:
    """The project a command works on: --project-root exactly, if it was given,
    otherwise the project containing the current directory."""
    if project_root is None:
        return discover_project_layout(Path.cwd())
    return resolve_project_layout(project_root)
