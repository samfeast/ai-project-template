import keyword
import re
from dataclasses import dataclass
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined

from tooling.codegen.module_structure import get_module_scripts
from tooling.constants import MODULES_PATH
from tooling.types.result import Error, Ok, Result, is_error
from tooling.utils import get_modules

TEMPLATE_DIR = Path(__file__).resolve().parent / "templates"

MODULE_NAME_PATTERN = re.compile(r"[a-z][a-z0-9]*(_[a-z0-9]+)*")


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


def create_module(module_name: str) -> Result[None, Error]:
    validated = _validate_module_name(module_name)
    if is_error(validated):
        return validated

    if module_name in get_modules():
        return Error(error_message=f"Module already exists: {module_name}")

    print(f"Creating module: {module_name}...\n")

    module_path = MODULES_PATH / module_name

    # Render everything before touching the filesystem, so a template error
    # (e.g. a missing variable) leaves no partial module behind.
    script_renderer = ScriptRenderer()
    rendered_scripts = [
        RenderedScript(
            path=module_path / script.path,
            content=script_renderer.render(
                template_name=script.template,
                variables=script.variables,
            ),
        )
        for script in get_module_scripts(module_name)
    ]

    try:
        module_path.mkdir()
        for script in rendered_scripts:
            script.path.parent.mkdir(parents=True, exist_ok=True)
            # "x": exclusive create, never overwrite an existing file
            with script.path.open("x") as f:
                f.write(script.content)
            print(f"Writing to {script.path.relative_to(MODULES_PATH)}")
    except FileExistsError as e:
        return Error(error_message=f"Refusing to overwrite existing path: {e.filename}")

    return Ok(None)


def _validate_module_name(module_name: str) -> Result[None, Error]:
    if not MODULE_NAME_PATTERN.fullmatch(module_name):
        return Error(
            error_message=f"Invalid module name {module_name!r}: must be lowercase snake_case "
            "(lowercase letters, digits and single underscores, starting with a letter)"
        )
    if keyword.iskeyword(module_name):
        return Error(error_message=f"Invalid module name {module_name!r}: reserved Python keyword")

    return Ok(None)
