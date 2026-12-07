from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ModuleScript:
    path: Path
    template: str
    variables: dict[str, str]


def get_module_scripts(module_name: str) -> list[ModuleScript]:
    return [
        ModuleScript(
            path=Path("__init__.py"),
            template="__init__.py.j2",
            variables={},
        ),
        ModuleScript(
            path=Path("api.py"),
            template="api.py.j2",
            variables={"MODULE_NAME": module_name},
        ),
        ModuleScript(
            path=Path(f"tests/{module_name}_vacuous_test.py"),
            template="vacuous_test.py.j2",
            variables={"MODULE_NAME": module_name},
        ),
    ]
