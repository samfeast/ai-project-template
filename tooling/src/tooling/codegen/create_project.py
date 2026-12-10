from pathlib import Path

from tooling.codegen.project_structure import MODULES_FILES, PACKAGE_FILES, ROOT_FILES
from tooling.codegen.render import render_files, write_files
from tooling.project_layout import ProjectLayout, resolve_project_layout
from tooling.types.errors import ValidationError
from tooling.types.result import Error, Ok, Result, is_error, unwrap_ok
from tooling.utils import validate_package_name


def create_project(project_root: Path, package_name: str | None) -> Result[None, Error]:
    """Generate a new project at project_root, which must not exist yet.

    package_name defaults to the name of the project directory. There is no
    way to rename or regenerate a project in place: delete it and create it
    again.
    """
    root = project_root.resolve()

    if package_name is None:
        package_name = root.name
        validate_res = validate_package_name(package_name)
        if is_error(validate_res):
            return ValidationError(
                error_message=f"{validate_res.error_message}. The package name defaults to the "
                "project directory's name: pass --name to choose one"
            )
    else:
        validate_res = validate_package_name(package_name)
        if is_error(validate_res):
            return validate_res

    if root.exists():
        return Error(
            error_message=f"Refusing to overwrite existing path: {root} "
            "(delete it first to recreate the project)"
        )

    layout = ProjectLayout(root=root, package_name=package_name)

    # Render everything before writing anything
    variables = {"PACKAGE_NAME": package_name}
    rendered_files = [
        *render_files(layout.root, ROOT_FILES, variables),
        *render_files(layout.package_path, PACKAGE_FILES, variables),
        *render_files(layout.modules_path, MODULES_FILES, variables),
    ]

    print(f"Creating project: {package_name} in {root}...\n")

    try:
        root.mkdir(parents=True)
    except FileExistsError as e:
        return Error(error_message=f"Refusing to overwrite existing path: {e.filename}")

    write_res = write_files(rendered_files, display_root=root)
    if is_error(write_res):
        return write_res

    # The project templates and ProjectLayout must agree on the layout
    layout_res = resolve_project_layout(root)
    if is_error(layout_res):
        return Error(error_message=f"Generated project is invalid: {layout_res.error_message}")
    if unwrap_ok(layout_res).package_name != package_name:
        return Error(
            error_message=f"Generated project has package "
            f"{unwrap_ok(layout_res).package_name!r}, expected {package_name!r}"
        )

    return Ok(None)
