import argparse
import sys
from collections.abc import Callable
from pathlib import Path
from typing import cast

from tooling.app_layout import AppLayout, resolve_app_layout
from tooling.cli import create_module_command, rename_package_command
from tooling.types.result import Error, Result, is_error, unwrap_ok

type CommandFunc = Callable[[argparse.Namespace, AppLayout], Result[None, Error]]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="tooling")
    parser.add_argument(
        "--app-root",
        type=Path,
        required=True,
        help="path to the app project (the directory containing its pyproject.toml)",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    create_module_command.register(subparsers)
    rename_package_command.register(subparsers)

    args = parser.parse_args(argv)

    layout_res = resolve_app_layout(cast("Path", args.app_root))
    if is_error(layout_res):
        return _report_error(layout_res)

    func = cast("CommandFunc", args.func)
    res = func(args, unwrap_ok(layout_res))
    if is_error(res):
        return _report_error(res)

    return 0


def _report_error(error: Error) -> int:
    details = ", ".join(f"{k}={v!r}" for k, v in error.metadata.items())
    message = error.error_message

    if details:
        message += f" ({details})"

    print(f"tooling: error: {message}", file=sys.stderr)
    return 1
