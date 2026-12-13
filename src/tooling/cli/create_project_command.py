import argparse
from pathlib import Path
from typing import cast

from tooling.cli.utils import SubparserRegistry
from tooling.codegen.create_project import create_project
from tooling.types.result import Error, Result


def _execute(args: argparse.Namespace, project_root: Path | None) -> Result[None, Error]:
    # The new project's path is this command's argument: there's no project
    # yet for --project-root to name (and ./tooling always passes one)
    if project_root is not None:
        return Error(
            error_message="create-project makes a new project, so it can't run on an "
            "existing one (--project-root, which ./tooling always passes). Run it with "
            "uvx instead: ai-project-template create-project <path>"
        )
    return create_project(cast("Path", args.path), args.name)


def register(subparsers: SubparserRegistry) -> None:
    parser = subparsers.add_parser(
        "create-project",
        help="Create a new project at PATH (which must not exist yet)",
    )

    parser.add_argument("path", type=Path, help="where to create the project")
    parser.add_argument(
        "--name",
        type=str,
        default=None,
        help="the project's package name (default: the project directory's name)",
    )
    parser.set_defaults(func=_execute)
