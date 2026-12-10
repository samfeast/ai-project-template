from pathlib import Path

import pytest

from tooling.app_layout import AppLayout
from tooling.codegen import create_module as create_module_mod
from tooling.codegen.create_module import create_module
from tooling.codegen.module_structure import MODULE_SCRIPTS, ModuleScript
from tooling.types.result import Ok, is_error, is_ok


def test_create_module_writes_files(layout: AppLayout, modules_path: Path) -> None:
    assert is_ok(create_module(layout, "billing"))

    module = modules_path / "billing"
    assert (module / "__init__.py").is_file()
    assert (module / "api.py").is_file()
    assert (module / "tests" / "__init__.py").is_file()
    assert "billing" in (module / "api.py").read_text()


def test_create_module_rejects_existing_module(layout: AppLayout, modules_path: Path) -> None:
    assert is_ok(create_module(layout, "billing"))
    api = modules_path / "billing" / "api.py"
    api.write_text("def charge() -> int:\n    return 1\n")

    assert is_error(create_module(layout, "billing"))
    assert "charge" in api.read_text()


def test_create_module_never_overwrites_existing_files(
    layout: AppLayout, modules_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Simulate an existing directory the existence check misses
    # (e.g. a case-insensitive filesystem collision)
    monkeypatch.setattr(AppLayout, "module_names", lambda _self: Ok([]))
    (modules_path / "billing").mkdir()
    api = modules_path / "billing" / "api.py"
    api.write_text("keep me\n")

    assert is_error(create_module(layout, "billing"))
    assert api.read_text() == "keep me\n"


def test_template_error_writes_nothing(
    layout: AppLayout, modules_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def broken_render(*_args: object, **_kwargs: object) -> str:
        raise RuntimeError("template failed")

    monkeypatch.setattr(create_module_mod.ScriptRenderer, "render", broken_render)

    with pytest.raises(RuntimeError):
        create_module(layout, "billing")
    assert not (modules_path / "billing").exists()


def test_create_module_fails_on_invalid_module_directory(
    layout: AppLayout, modules_path: Path
) -> None:
    (modules_path / "Invoices").mkdir()

    res = create_module(layout, "billing")
    assert is_error(res)
    assert "Invoices" in res.error_message
    assert not (modules_path / "billing").exists()


def _record_render_variables(monkeypatch: pytest.MonkeyPatch) -> dict[str, dict[str, str]]:
    """Patch ScriptRenderer.render to record the variables passed per template."""
    seen: dict[str, dict[str, str]] = {}
    original = create_module_mod.ScriptRenderer.render

    def recording_render(
        self: create_module_mod.ScriptRenderer, *, template_name: str, variables: dict[str, str]
    ) -> str:
        seen[template_name] = variables
        return original(self, template_name=template_name, variables=variables)

    monkeypatch.setattr(create_module_mod.ScriptRenderer, "render", recording_render)
    return seen


def test_templates_receive_package_and_module_names(
    layout: AppLayout, package_name: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen = _record_render_variables(monkeypatch)

    assert is_ok(create_module(layout, "billing"))
    assert seen.keys() == {script.template for script in MODULE_SCRIPTS}
    shared = {"PACKAGE_NAME": package_name, "MODULE_NAME": "billing"}
    assert all(variables.items() >= shared.items() for variables in seen.values())


def test_script_variables_are_merged_with_shared_variables(
    layout: AppLayout, package_name: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen = _record_render_variables(monkeypatch)
    monkeypatch.setattr(
        create_module_mod,
        "MODULE_SCRIPTS",
        (
            ModuleScript(path=Path("api.py"), template="api.py.j2", variables={"EXTRA": "x"}),
            ModuleScript(path=Path("__init__.py"), template="module_init.py.j2"),
        ),
    )

    assert is_ok(create_module(layout, "billing"))
    assert seen == {
        "api.py.j2": {"PACKAGE_NAME": package_name, "MODULE_NAME": "billing", "EXTRA": "x"},
        "module_init.py.j2": {"PACKAGE_NAME": package_name, "MODULE_NAME": "billing"},
    }
