import argparse
from pathlib import Path

from tooling.cli.utils import SubparserRegistry
from tooling.codegen.create_project import create_project
from tooling.types.result import Error, Result


def _execute(args: argparse.Namespace, project_root: Path) -> Result[None, Error]:
    return create_project(project_root, args.name)


def register(subparsers: SubparserRegistry) -> None:
    parser = subparsers.add_parser(
        "create-project",
        help="Create a new project at --project-root (which must not exist yet)",
    )

    parser.add_argument(
        "--name",
        type=str,
        default=None,
        help="the project's package name (default: the project directory's name)",
    )
    parser.set_defaults(func=_execute)
