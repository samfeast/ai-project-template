from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined

from tooling.types.result import Error, Ok, Result

_TEMPLATE_DIR = Path(__file__).resolve().parent / "templates"


@dataclass(frozen=True)
class TemplateFile:
    # A file to generate, rendering `template` to `path`
    path: Path
    template: str
    variables: dict[str, str] = field(default_factory=dict)
    # Written with execute permission (e.g. a git hook)
    executable: bool = False


@dataclass(frozen=True)
class RenderedFile:
    path: Path
    content: str
    executable: bool = False


class TemplateRenderer:
    def __init__(self) -> None:
        self.env = Environment(
            loader=FileSystemLoader(_TEMPLATE_DIR),
            undefined=StrictUndefined,
            keep_trailing_newline=True,
        )

    def render(self, *, template_name: str, variables: dict[str, str]) -> str:
        return self.env.get_template(template_name).render(**variables)


def render_files(
    *,
    base_path: Path,
    files: Iterable[TemplateFile],
    shared_variables: dict[str, str],
) -> list[RenderedFile]:
    renderer = TemplateRenderer()
    return [
        RenderedFile(
            path=base_path / file.path,
            content=renderer.render(
                template_name=file.template,
                variables=shared_variables | file.variables,
            ),
            executable=file.executable,
        )
        for file in files
    ]


def write_files(*, files: Iterable[RenderedFile], display_root: Path) -> Result[None, Error]:
    try:
        for file in files:
            file.path.parent.mkdir(parents=True, exist_ok=True)
            with file.path.open("x") as f:
                f.write(file.content)
            if file.executable:
                file.path.chmod(file.path.stat().st_mode | 0o111)

            print(f"Writing to {file.path.relative_to(display_root)}")
    except FileExistsError as e:
        return Error(error_message=f"Refusing to overwrite existing path: {e.filename}")

    return Ok(None)
