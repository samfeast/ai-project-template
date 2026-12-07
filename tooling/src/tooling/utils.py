from tooling.constants import MODULES_PATH


def get_modules() -> list[str]:
    return [p.name for p in MODULES_PATH.iterdir() if p.is_dir()]
