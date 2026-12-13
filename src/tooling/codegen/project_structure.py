from pathlib import Path

from tooling.codegen.render import TemplateFile

# Files of a new project, grouped by the ProjectLayout directory they're
# relative to, so the layout itself (src/<package>/modules) is only ever
# defined by ProjectLayout. All are rendered with:
#   PACKAGE_NAME: the project's import package, e.g. "example"
#   TOOLING_SOURCE: the uv requirement source of this release of tooling,
#     e.g. "git+https://github.com/owner/repo@v1.2.3"

# Relative to ProjectLayout.root
ROOT_FILES: tuple[TemplateFile, ...] = (
    TemplateFile(path=Path("pyproject.toml"), template="project/pyproject.toml.j2"),
    TemplateFile(path=Path("README.md"), template="project/README.md.j2"),
    TemplateFile(path=Path(".python-version"), template="project/python-version.j2"),
    TemplateFile(
        path=Path(".tooling/pyproject.toml"), template="project/tooling-pyproject.toml.j2"
    ),
    # The Python tooling runs on, which is independent of the project's own
    TemplateFile(
        path=Path(".tooling/.python-version"), template="project/tooling-python-version.j2"
    ),
    TemplateFile(path=Path("tooling"), template="project/tooling.j2", executable=True),
    TemplateFile(path=Path(".gitignore"), template="project/gitignore.j2"),
    TemplateFile(path=Path("Makefile"), template="project/Makefile.j2"),
    TemplateFile(path=Path("ruff.toml"), template="project/ruff.toml.j2"),
    TemplateFile(path=Path("ty.toml"), template="project/ty.toml.j2"),
    TemplateFile(
        path=Path(".githooks/pre-commit"), template="project/pre-commit.j2", executable=True
    ),
)

# Relative to ProjectLayout.package_path
PACKAGE_FILES: tuple[TemplateFile, ...] = (
    TemplateFile(path=Path("__init__.py"), template="project/package_init.py.j2"),
    TemplateFile(path=Path("main.py"), template="project/main.py.j2"),
)

# Relative to ProjectLayout.modules_path
MODULES_FILES: tuple[TemplateFile, ...] = (
    TemplateFile(path=Path("__init__.py"), template="project/modules_init.py.j2"),
)
