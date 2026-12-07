import sys
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined

from tooling.codegen.module_structure import get_module_scripts
from tooling.constants import MODULES_PATH
from tooling.utils import get_modules

TEMPLATE_DIR = Path(__file__).resolve().parent / "templates"


class ModuleGenerator:
    def __init__(self):
        self.env = Environment(
            loader=FileSystemLoader(TEMPLATE_DIR),
            undefined=StrictUndefined,
            keep_trailing_newline=True,
        )

    def generate_script(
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


def create_module(module_name: str) -> None:
    print(f"Creating module: {module_name}...\n")

    if module_name in get_modules():
        sys.exit(f"Module already exists: {module_name}")

    module_path = MODULES_PATH / module_name
    module_generator = ModuleGenerator()

    for script in get_module_scripts(module_name):
        module_generator.generate_script(
            template_name=script.template,
            output_path=module_path / script.path,
            variables=script.variables,
        )
