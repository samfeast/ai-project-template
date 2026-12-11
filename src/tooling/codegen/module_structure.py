from pathlib import Path

from tooling.codegen.render import TemplateFile

# Files of a new module, relative to the module's directory. Rendered with:
#   PACKAGE_NAME: the project's import package, e.g. "example"
#   MODULE_NAME:  the module being created, e.g. "billing"
MODULE_FILES: tuple[TemplateFile, ...] = (
    TemplateFile(path=Path("__init__.py"), template="module/module_init.py.j2"),
    TemplateFile(path=Path("api.py"), template="module/api.py.j2"),
    TemplateFile(path=Path("tests/__init__.py"), template="module/test_init.py.j2"),
)
