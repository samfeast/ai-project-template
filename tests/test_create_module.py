from pathlib import Path

import pytest

from tooling.codegen import create_module as create_module_mod
from tooling.codegen import render as render_mod
from tooling.codegen.create_module import create_module
from tooling.codegen.module_structure import MODULE_FILES
from tooling.codegen.render import TemplateFile
from tooling.project_layout import ProjectLayout
from tooling.types.result import Ok, is_error, is_ok


def test_create_module_writes_files(layout: ProjectLayout, modules_path: Path) -> None:
    assert is_ok(create_module(layout, "billing"))

    module = modules_path / "billing"
    assert (module / "__init__.py").is_file()
    assert (module / "api.py").is_file()
    assert (module / "tests" / "__init__.py").is_file()
    assert "billing" in (module / "api.py").read_text()


def test_create_module_rejects_existing_module(layout: ProjectLayout, modules_path: Path) -> None:
    assert is_ok(create_module(layout, "billing"))
    api = modules_path / "billing" / "api.py"
    api.write_text("def charge() -> int:\n    return 1\n")

    assert is_error(create_module(layout, "billing"))
    assert "charge" in api.read_text()


def test_create_module_never_overwrites_existing_files(
    layout: ProjectLayout, modules_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Simulate an existing directory the existence check misses
    # (e.g. a case-insensitive filesystem collision)
    monkeypatch.setattr(ProjectLayout, "module_names", lambda _self: Ok([]))
    (modules_path / "billing").mkdir()
    api = modules_path / "billing" / "api.py"
    api.write_text("keep me\n")

    assert is_error(create_module(layout, "billing"))
    assert api.read_text() == "keep me\n"


def test_template_error_writes_nothing(
    layout: ProjectLayout, modules_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def broken_render(*_args: object, **_kwargs: object) -> str:
        raise RuntimeError("template failed")

    monkeypatch.setattr(render_mod.TemplateRenderer, "render", broken_render)

    with pytest.raises(RuntimeError):
        create_module(layout, "billing")
    assert not (modules_path / "billing").exists()


def test_create_module_fails_on_invalid_module_directory(
    layout: ProjectLayout, modules_path: Path
) -> None:
    (modules_path / "Invoices").mkdir()

    res = create_module(layout, "billing")
    assert is_error(res)
    assert "Invoices" in res.error_message
    assert not (modules_path / "billing").exists()


def test_templates_receive_package_and_module_names(
    layout: ProjectLayout, package_name: str, render_calls: dict[str, dict[str, str]]
) -> None:
    seen = render_calls

    assert is_ok(create_module(layout, "billing"))
    assert seen.keys() == {file.template for file in MODULE_FILES}
    shared = {"PACKAGE_NAME": package_name, "MODULE_NAME": "billing"}
    assert all(variables.items() >= shared.items() for variables in seen.values())


def test_file_variables_are_merged_with_shared_variables(
    layout: ProjectLayout,
    package_name: str,
    render_calls: dict[str, dict[str, str]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        create_module_mod,
        "MODULE_FILES",
        (
            TemplateFile(
                path=Path("api.py"), template="module/api.py.j2", variables={"EXTRA": "x"}
            ),
            TemplateFile(path=Path("__init__.py"), template="module/module_init.py.j2"),
        ),
    )

    assert is_ok(create_module(layout, "billing"))
    assert render_calls == {
        "module/api.py.j2": {"PACKAGE_NAME": package_name, "MODULE_NAME": "billing", "EXTRA": "x"},
        "module/module_init.py.j2": {"PACKAGE_NAME": package_name, "MODULE_NAME": "billing"},
    }


def test_reports_written_paths_relative_to_project_root(
    layout: ProjectLayout, capsys: pytest.CaptureFixture[str]
) -> None:
    assert is_ok(create_module(layout, "billing"))

    module = f"src/{layout.package_name}/modules/billing"
    out = capsys.readouterr().out
    assert f"Writing to {module}/api.py\n" in out
    assert f"Writing to {module}/tests/__init__.py\n" in out
