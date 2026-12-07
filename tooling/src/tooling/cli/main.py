import argparse

from tooling.cli import create_module_command


def main() -> int:
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(dest="command", required=True)

    create_module_command.register(subparsers)

    args = parser.parse_args()
    args.func(args)

    return 0


if __name__ == "__main__":
    main()
