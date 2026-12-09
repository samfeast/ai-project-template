import argparse
from collections.abc import Callable
from typing import cast

from tooling.cli import create_module_command


def main() -> int:
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(dest="command", required=True)

    create_module_command.register(subparsers)

    args = parser.parse_args()

    func = cast("Callable[[argparse.Namespace], int]", args.func)
    return func(args)


if __name__ == "__main__":
    main()
