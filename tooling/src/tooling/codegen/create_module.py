from tooling.codegen.module_structure import MODULE_FILES
from tooling.codegen.render import render_files, write_files
from tooling.project_layout import ProjectLayout
from tooling.types.result import Error, Result, is_error, unwrap_ok
from tooling.utils import validate_module_name


def create_module(layout: ProjectLayout, module_name: str) -> Result[None, Error]:
    validate_module_name_res = validate_module_name(module_name)
    if is_error(validate_module_name_res):
        return validate_module_name_res

    existing_module_names_res = layout.module_names()
    if is_error(existing_module_names_res):
        return existing_module_names_res

    if module_name in unwrap_ok(existing_module_names_res):
        return Error(error_message=f"Module already exists: {module_name}")

    module_path = layout.modules_path / module_name

    # Render everything before writing anything
    rendered_files = render_files(
        module_path,
        MODULE_FILES,
        {"PACKAGE_NAME": layout.package_name, "MODULE_NAME": module_name},
    )

    print(f"Creating module: {module_name}...\n")

    try:
        module_path.mkdir()
    except FileExistsError as e:
        return Error(error_message=f"Refusing to overwrite existing path: {e.filename}")

    return write_files(rendered_files, display_root=layout.modules_path)
