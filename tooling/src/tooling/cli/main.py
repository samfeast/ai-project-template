import argparse
from collections.abc import Callable
from pathlib import Path
from typing import cast

from tooling.app_layout import AppLayout, resolve_app_layout
from tooling.cli import create_module_command
from tooling.types.result import is_error, unwrap_ok

type CommandFunc = Callable[[argparse.Namespace, AppLayout], int]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--app-root",
        type=Path,
        required=True,
        help="path to the app project (the directory containing its pyproject.toml)",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    create_module_command.register(subparsers)

    args = parser.parse_args(argv)

    layout_res = resolve_app_layout(cast("Path", args.app_root))
    if is_error(layout_res):
        raise layout_res

    func = cast("CommandFunc", args.func)
    return func(args, unwrap_ok(layout_res))
