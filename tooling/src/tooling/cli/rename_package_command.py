import argparse

from tooling.app_layout import AppLayout
from tooling.cli.utils import SubparserRegistry
from tooling.refactor.rename_package import rename_package
from tooling.types.result import Error, Result


def _execute(args: argparse.Namespace, layout: AppLayout) -> Result[None, Error]:
    return rename_package(layout, args.name)


def register(subparsers: SubparserRegistry) -> None:
    parser = subparsers.add_parser(
        "rename-package",
        help="Rename the app's package (one-off, for a fresh project)",
    )

    parser.add_argument("--name", type=str, required=True, help="new package name (snake_case)")
    parser.set_defaults(func=_execute)
