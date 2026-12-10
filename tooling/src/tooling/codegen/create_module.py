from dataclasses import dataclass
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined

from tooling.app_layout import AppLayout
from tooling.codegen.module_structure import MODULE_SCRIPTS
from tooling.types.result import Error, Ok, Result, is_error, unwrap_ok
from tooling.utils import validate_module_name

TEMPLATE_DIR = Path(__file__).resolve().parent / "templates"


@dataclass(frozen=True)
class RenderedScript:
    path: Path
    content: str


class ScriptRenderer:
    def __init__(self) -> None:
        self.env = Environment(
            loader=FileSystemLoader(TEMPLATE_DIR),
            undefined=StrictUndefined,
            keep_trailing_newline=True,
        )

    def render(self, *, template_name: str, variables: dict[str, str]) -> str:
        return self.env.get_template(template_name).render(**variables)


def create_module(layout: AppLayout, module_name: str) -> Result[None, Error]:
    validate_module_name_res = validate_module_name(module_name)
    if is_error(validate_module_name_res):
        return validate_module_name_res

    existing_module_names_res = layout.module_names()
    if is_error(existing_module_names_res):
        return existing_module_names_res

    if module_name in unwrap_ok(existing_module_names_res):
        return Error(error_message=f"Module already exists: {module_name}")

    print(f"Creating module: {module_name}...\n")

    module_path = layout.modules_path / module_name

    script_renderer = ScriptRenderer()
    rendered_scripts = [
        RenderedScript(
            path=module_path / script.path,
            content=script_renderer.render(
                template_name=script.template,
                variables=script.variables
                | {"PACKAGE_NAME": layout.package_name, "MODULE_NAME": module_name},
            ),
        )
        for script in MODULE_SCRIPTS
    ]

    try:
        module_path.mkdir()
        for script in rendered_scripts:
            script.path.parent.mkdir(parents=True, exist_ok=True)
            with script.path.open("x") as f:
                f.write(script.content)

            print(f"Writing to {script.path.relative_to(layout.modules_path)}")
    except FileExistsError as e:
        return Error(error_message=f"Refusing to overwrite existing path: {e.filename}")

    return Ok(None)
