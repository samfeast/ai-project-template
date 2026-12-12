from pathlib import Path

from tooling.codegen.init_git import init_git
from tooling.codegen.project_structure import MODULES_FILES, PACKAGE_FILES, ROOT_FILES
from tooling.codegen.render import render_files, write_files
from tooling.codegen.tooling_release import tooling_release
from tooling.project_layout import ProjectLayout
from tooling.types.errors import ValidationError
from tooling.types.result import Error, Result, is_error
from tooling.utils import validate_package_name


def create_project(project_root: Path, package_name: str | None) -> Result[None, Error]:
    root = project_root.resolve()

    is_default_package_name = package_name is None
    if package_name is None:
        package_name = root.name

    res = validate_package_name(package_name)
    if is_error(res):
        if is_default_package_name:
            return ValidationError(
                error_message=f"{res.error_message}. The package name defaults to the "
                "project directory's name: pass --name to choose one"
            )
        return res

    if root.exists():
        return Error(
            error_message=f"Refusing to overwrite existing path: {root} "
            "(delete it first to recreate the project)"
        )

    layout = ProjectLayout(root=root, package_name=package_name)

    release = tooling_release()
    variables = {
        "PACKAGE_NAME": package_name,
        "TOOLING_REPOSITORY": release.repository,
        "TOOLING_VERSION": release.version,
    }
    rendered_files = [
        *render_files(
            base_path=layout.root,
            files=ROOT_FILES,
            shared_variables=variables,
        ),
        *render_files(
            base_path=layout.package_path,
            files=PACKAGE_FILES,
            shared_variables=variables,
        ),
        *render_files(
            base_path=layout.modules_path,
            files=MODULES_FILES,
            shared_variables=variables,
        ),
    ]

    print(f"Creating project: {package_name} in {root}...\n")

    try:
        root.mkdir(parents=True)
    except FileExistsError as e:
        return Error(error_message=f"Refusing to overwrite existing path: {e.filename}")

    res = write_files(files=rendered_files, display_root=root)
    if is_error(res):
        return res

    return init_git(root)
