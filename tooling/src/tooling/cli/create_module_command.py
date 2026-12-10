import argparse

from tooling.app_layout import AppLayout
from tooling.cli.utils import SubparserRegistry
from tooling.codegen.create_module import create_module
from tooling.types.result import Error, Result


def _execute(args: argparse.Namespace, layout: AppLayout) -> Result[None, Error]:
    return create_module(layout, args.name)


def register(subparsers: SubparserRegistry) -> None:
    parser = subparsers.add_parser("create-module", help="Create a new module")

    parser.add_argument("--name", type=str, required=True)
    parser.set_defaults(func=_execute)
