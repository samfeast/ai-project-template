import argparse

from tooling.cli.utils import SubparserRegistry
from tooling.codegen.create_module import create_module
from tooling.types.result import is_error


def _execute(args: argparse.Namespace) -> int:
    res = create_module(args.name)
    if is_error(res):
        print(res.error_message)
        return 1
    return 0


def register(subparsers: SubparserRegistry) -> None:
    parser = subparsers.add_parser("create-module", help="Create a new module")

    parser.add_argument("--name", type=str, required=True)
    parser.set_defaults(func=_execute)
