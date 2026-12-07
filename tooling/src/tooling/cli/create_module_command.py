import argparse

from tooling.cli.utils import SubparserRegistry
from tooling.codegen.create_module import create_module


def _execute(args: argparse.Namespace) -> None:
    create_module(args.name)


def register(subparsers: SubparserRegistry) -> None:
    parser = subparsers.add_parser("create-module", help="Create a new module")

    parser.add_argument("--name", type=str, required=True)
    parser.set_defaults(func=_execute)
