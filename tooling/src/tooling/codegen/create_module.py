import keyword
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined

from tooling.codegen.module_structure import get_module_scripts
from tooling.constants import MODULES_PATH
from tooling.utils import get_modules

TEMPLATE_DIR = Path(__file__).resolve().parent / "templates"


class ScriptGenerator:
    def __init__(self):
        self.env = Environment(
            loader=FileSystemLoader(TEMPLATE_DIR),
            undefined=StrictUndefined,
            keep_trailing_newline=True,
        )

    def create(
        self,
        *,
        template_name: str,
        output_path: Path,
        variables: dict[str, str],
    ):
        template = self.env.get_template(template_name)
        generated = template.render(**variables)

        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(generated)

        print(f"Writing to {output_path.relative_to(MODULES_PATH)}")


def _validate_module_name(module_name: str) -> None:
    if not module_name.isidentifier():
        raise ValueError(
            f"Invalid module name {module_name!r}: must be a valid Python identifier "
            "(letters, digits and underscores, not starting with a digit)"
        )
    if keyword.iskeyword(module_name):
        raise ValueError(f"Invalid module name {module_name!r}: reserved Python keyword")


def create_module(module_name: str) -> bool:
    """Create a module scaffold. Returns True if created, False if it already exists.

    Raises ValueError if the name is not a valid module name.
    """
    _validate_module_name(module_name)

    print(f"Creating module: {module_name}...\n")

    if module_name in get_modules():
        print(f"Module already exists: {module_name}")
        return False

    module_path = MODULES_PATH / module_name
    script_generator = ScriptGenerator()

    for script in get_module_scripts(module_name):
        script_generator.create(
            template_name=script.template,
            output_path=module_path / script.path,
            variables=script.variables,
        )

    return True
