import argparse
import sys
from collections.abc import Callable
from pathlib import Path
from typing import cast

from tooling.cli import create_module_command, create_project_command
from tooling.types.result import Error, Result, is_error

# Commands receive the raw --project-root: those that work on an existing
# project resolve (and so validate) it with resolve_project_layout themselves,
# since create-project runs before there is anything to resolve
type CommandFunc = Callable[[argparse.Namespace, Path], Result[None, Error]]

PROG = "ai-project-template"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog=PROG)
    parser.add_argument(
        "--project-root",
        type=Path,
        default=Path(),
        help="path to the project: the directory containing its pyproject.toml "
        "(default: the current directory)",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    create_project_command.register(subparsers)
    create_module_command.register(subparsers)

    args = parser.parse_args(argv)

    func = cast("CommandFunc", args.func)
    res = func(args, cast("Path", args.project_root))
    if is_error(res):
        return _report_error(res)

    return 0


def _report_error(error: Error) -> int:
    details = ", ".join(f"{k}={v!r}" for k, v in error.metadata.items())
    message = error.error_message

    if details:
        message += f" ({details})"

    print(f"{PROG}: error: {message}", file=sys.stderr)
    return 1
