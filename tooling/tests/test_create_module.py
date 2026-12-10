from pathlib import Path

import pytest

from tooling.codegen import create_module as create_module_mod
from tooling.codegen.create_module import _validate_module_name, create_module
from tooling.types.result import is_error, is_ok, unwrap_ok


@pytest.mark.parametrize("name", ["billing", "user_accounts", "v2", "oauth2_tokens"])
def test_valid_names(name: str) -> None:
    res = _validate_module_name(name)
    assert is_ok(res)
    assert unwrap_ok(res) is None


@pytest.mark.parametrize(
    "name",
    [
        "1bad",
        "has-dash",
        "",
        "class",
        "Billing",
        "userAccounts",
        "_private",
        "__pycache__",
        "trailing_",
        "double__underscore",
    ],
)
def test_invalid_names(name: str) -> None:
    assert is_error(_validate_module_name(name))


@pytest.fixture
def modules_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setattr(create_module_mod, "MODULES_PATH", tmp_path)
    monkeypatch.setattr("tooling.utils.MODULES_PATH", tmp_path)
    return tmp_path


def test_create_module_writes_files(modules_path: Path) -> None:
    assert is_ok(create_module("billing"))

    module = modules_path / "billing"
    assert (module / "__init__.py").is_file()
    assert (module / "api.py").is_file()
    assert (module / "tests" / "__init__.py").is_file()
    assert "billing" in (module / "api.py").read_text()


def test_create_module_rejects_existing_module(modules_path: Path) -> None:
    assert is_ok(create_module("billing"))
    api = modules_path / "billing" / "api.py"
    api.write_text("def charge() -> int:\n    return 1\n")

    assert is_error(create_module("billing"))
    assert "charge" in api.read_text()


def test_create_module_never_overwrites_existing_files(
    modules_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Simulate an existing directory the existence check misses
    # (e.g. a case-insensitive filesystem collision)
    monkeypatch.setattr(create_module_mod, "get_modules", lambda: [])
    (modules_path / "billing").mkdir()
    api = modules_path / "billing" / "api.py"
    api.write_text("keep me\n")

    assert is_error(create_module("billing"))
    assert api.read_text() == "keep me\n"


def test_template_error_writes_nothing(modules_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def broken_render(*_args: object, **_kwargs: object) -> str:
        raise RuntimeError("template failed")

    monkeypatch.setattr(create_module_mod.ScriptRenderer, "render", broken_render)

    with pytest.raises(RuntimeError):
        create_module("billing")
    assert not (modules_path / "billing").exists()
