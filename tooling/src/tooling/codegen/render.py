from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined

from tooling.types.result import Error, Ok, Result

TEMPLATE_DIR = Path(__file__).resolve().parent / "templates"


@dataclass(frozen=True)
class TemplateFile:
    """A file to generate: `template` rendered to `path`.

    `path` is relative to the directory the file set is written into. The
    template receives the variables shared by its file set (see the callers of
    render_files), merged with its own `variables`.
    """

    path: Path
    template: str
    variables: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class RenderedFile:
    path: Path
    content: str


class TemplateRenderer:
    def __init__(self) -> None:
        self.env = Environment(
            loader=FileSystemLoader(TEMPLATE_DIR),
            undefined=StrictUndefined,
            keep_trailing_newline=True,
        )

    def render(self, *, template_name: str, variables: dict[str, str]) -> str:
        return self.env.get_template(template_name).render(**variables)


def render_files(
    base_path: Path, files: Iterable[TemplateFile], shared_variables: dict[str, str]
) -> list[RenderedFile]:
    renderer = TemplateRenderer()
    return [
        RenderedFile(
            path=base_path / file.path,
            content=renderer.render(
                template_name=file.template,
                variables=shared_variables | file.variables,
            ),
        )
        for file in files
    ]


def write_files(files: Iterable[RenderedFile], *, display_root: Path) -> Result[None, Error]:
    """Write rendered files, creating parent directories. Never overwrites a file."""
    try:
        for file in files:
            file.path.parent.mkdir(parents=True, exist_ok=True)
            with file.path.open("x") as f:
                f.write(file.content)

            print(f"Writing to {file.path.relative_to(display_root)}")
    except FileExistsError as e:
        return Error(error_message=f"Refusing to overwrite existing path: {e.filename}")

    return Ok(None)
