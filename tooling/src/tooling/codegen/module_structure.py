from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class ModuleScript:
    path: Path
    template: str
    variables: dict[str, str] = field(default_factory=dict)


def get_module_scripts(module_name: str) -> list[ModuleScript]:
    return [
        ModuleScript(
            path=Path("__init__.py"),
            template="module_init.py.j2",
        ),
        ModuleScript(
            path=Path("api.py"),
            template="api.py.j2",
            variables={"MODULE_NAME": module_name},
        ),
        ModuleScript(
            path=Path(f"tests/__init__.py"),
            template="test_init.py.j2",
        ),
    ]
