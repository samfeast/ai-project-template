import argparse
from typing import Protocol


class SubparserRegistry(Protocol):
    def add_parser(
        self,
        name: str,
        **kwargs,
    ) -> argparse.ArgumentParser: ...
