import argparse
from pathlib import Path

from tooling.cli.utils import SubparserRegistry
from tooling.codegen.create_module import create_module
from tooling.project_layout import resolve_project_layout
from tooling.types.result import Error, Result, is_error, unwrap_ok


def _execute(args: argparse.Namespace, project_root: Path) -> Result[None, Error]:
    layout_res = resolve_project_layout(project_root)
    if is_error(layout_res):
        return layout_res

    return create_module(unwrap_ok(layout_res), args.name)


def register(subparsers: SubparserRegistry) -> None:
    parser = subparsers.add_parser("create-module", help="Create a new module in the project")

    parser.add_argument("--name", type=str, required=True)
    parser.set_defaults(func=_execute)
