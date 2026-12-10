import ast
from collections.abc import MutableMapping
from pathlib import Path

import tomlkit
from tomlkit.exceptions import TOMLKitError

from tooling.app_layout import AppLayout
from tooling.types.result import Error, Ok, Result, is_error, unwrap_ok
from tooling.utils import validate_package_name


def rename_package(layout: AppLayout, new_name: str) -> Result[None, Error]:
    """Rename the app's import package, e.g. `app` -> `my_proj`.

    Moves src/<old>/ to src/<new>/ and updates pyproject.toml: the package name
    (`[tool.uv.build-backend] module-name` if set, else `[project] name`) and
    the module path of any console script pointing into the package. Script
    names (e.g. `app`) are kept, so `uv run app` and the Makefile are unaffected.

    Meant for a fresh project: refuses if any code in the package imports the
    package by name, since those imports would need rewriting.
    """
    validate_res = validate_package_name(new_name)
    if is_error(validate_res):
        return validate_res

    old_name = layout.package_name
    if new_name == old_name:
        return Error(error_message=f"Package is already named {old_name!r}")

    new_path = layout.root / "src" / new_name
    if new_path.exists():
        return Error(error_message=f"Refusing to overwrite existing path: {new_path}")

    importers_res = _files_importing(layout.package_path, old_name)
    if is_error(importers_res):
        return importers_res
    importers = unwrap_ok(importers_res)
    if importers:
        return Error(
            error_message=f"Cannot rename: code imports the {old_name!r} package by name, and "
            f"renaming is only supported before that happens. Importing files: "
            + ", ".join(str(p.relative_to(layout.root)) for p in importers)
        )

    pyproject_path = layout.root / "pyproject.toml"
    old_pyproject = pyproject_path.read_text()
    new_pyproject_res = _renamed_pyproject(old_pyproject, old_name, new_name)
    if is_error(new_pyproject_res):
        return new_pyproject_res

    # Everything is validated and computed before the first write. The two
    # writes are rolled back together if the second fails.
    pyproject_path.write_text(unwrap_ok(new_pyproject_res))
    try:
        layout.package_path.rename(new_path)
    except OSError as e:
        pyproject_path.write_text(old_pyproject)
        return Error(error_message=f"Could not move {layout.package_path} to {new_path}: {e}")

    old_rel, new_rel = (p.relative_to(layout.root) for p in (layout.package_path, new_path))
    print(f"Renamed package {old_name!r} to {new_name!r}")
    print(f"Moved {old_rel} to {new_rel}")
    print(f"Updated {pyproject_path.relative_to(layout.root)} (uv.lock is refreshed on next sync)")
    return Ok(None)


def _files_importing(package_path: Path, package_name: str) -> Result[list[Path], Error]:
    """Python files under package_path with an absolute import of package_name."""

    def imports_package(module: str) -> bool:
        return module == package_name or module.startswith(f"{package_name}.")

    importers: list[Path] = []
    for path in sorted(package_path.rglob("*.py")):
        try:
            tree = ast.parse(path.read_text(), filename=str(path))
        except SyntaxError as e:
            return Error(error_message=f"Cannot check imports, syntax error in {path}: {e}")

        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                modules = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module is not None:
                modules = [node.module]
            else:
                continue
            if any(imports_package(m) for m in modules):
                importers.append(path)
                break

    return Ok(importers)


def _renamed_pyproject(text: str, old_name: str, new_name: str) -> Result[str, Error]:
    """pyproject.toml text with the package renamed. Formatting and comments are kept."""
    try:
        doc = tomlkit.parse(text)
    except TOMLKitError as e:
        return Error(error_message=f"Invalid TOML in pyproject.toml: {e}")

    project = doc.get("project", {})
    build_backend = doc.get("tool", {}).get("uv", {}).get("build-backend", {})
    if not isinstance(project, MutableMapping) or not isinstance(build_backend, MutableMapping):
        return Error(error_message="Unexpected pyproject.toml structure")

    # Update whichever key the package name is derived from (see AppLayout)
    if "module-name" in build_backend:
        build_backend["module-name"] = new_name
    else:
        project["name"] = new_name

    scripts = project.get("scripts", {})
    if not isinstance(scripts, MutableMapping):
        return Error(error_message="Unexpected [project.scripts] structure in pyproject.toml")
    for script_name, target in list(scripts.items()):
        module, sep, attr = str(target).partition(":")
        if module == old_name or module.startswith(f"{old_name}."):
            scripts[script_name] = new_name + module.removeprefix(old_name) + sep + attr

    return Ok(tomlkit.dumps(doc))
