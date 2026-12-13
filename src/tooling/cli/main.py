import argparse
import sys
from collections.abc import Callable
from pathlib import Path
from typing import cast

from tooling.cli import create_module_command, create_project_command
from tooling.codegen.tooling_release import tooling_release
from tooling.types.result import Error, Result, is_error

# Commands receive the raw --project-root, None if it wasn't given: those that
# work on an existing project get (and so validate) it with
# cli.utils.project_layout, which discovers it when it's None. create-project
# makes the project, so it takes its path as an argument instead.
type CommandFunc = Callable[[argparse.Namespace, Path | None], Result[None, Error]]

PROG = "ai-project-template"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog=PROG)
    # In a project, `./tooling --version` is the release it pins
    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {tooling_release().version}"
    )
    parser.add_argument(
        "--project-root",
        type=Path,
        default=None,
        help="path to the project: the directory containing its pyproject.toml "
        "(default: the nearest one, from the current directory upwards)",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    create_project_command.register(subparsers)
    create_module_command.register(subparsers)

    args = parser.parse_args(argv)

    func = cast("CommandFunc", args.func)
    res = func(args, cast("Path | None", args.project_root))
    if is_error(res):
        return _report_error(res)

    return 0


def _report_error(error: Error) -> int:
    message = error.error_message
    details = ", ".join(f"{k}={v!r}" for k, v in error.metadata.items())

    if details:
        message += f" ({details})"

    print(f"{PROG}: error: {message}", file=sys.stderr)
    return 1
