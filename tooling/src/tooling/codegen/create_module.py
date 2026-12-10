import keyword
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined

from tooling.codegen.module_structure import get_module_scripts
from tooling.constants import MODULES_PATH
from tooling.types.result import Error, Ok, Result, is_error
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
    ) -> None:
        template = self.env.get_template(template_name)
        generated = template.render(**variables)

        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(generated)

        print(f"Writing to {output_path.relative_to(MODULES_PATH)}")


def create_module(module_name: str) -> Result[None, Error]:
    validated = _validate_module_name(module_name)
    if is_error(validated):
        return validated

    if module_name in get_modules():
        return Error(error_message=f"Module already exists: {module_name}")

    print(f"Creating module: {module_name}...\n")

    module_path = MODULES_PATH / module_name
    script_generator = ScriptGenerator()

    for script in get_module_scripts(module_name):
        script_generator.create(
            template_name=script.template,
            output_path=module_path / script.path,
            variables=script.variables,
        )

    return Ok(None)


def _validate_module_name(module_name: str) -> Result[None, Error]:
    if not module_name.isidentifier():
        return Error(
            error_message=f"Invalid module name {module_name!r}: must be a valid Python identifier "
            "(letters, digits and underscores, not starting with a digit)"
        )
    if keyword.iskeyword(module_name):
        return Error(error_message=f"Invalid module name {module_name!r}: reserved Python keyword")

    return Ok(None)
