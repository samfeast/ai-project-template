import pytest

from tooling.codegen.create_module import _validate_module_name
from tooling.types.result import is_error, is_ok, unwrap_ok


@pytest.mark.parametrize("name", ["billing", "user_accounts", "v2"])
def test_valid_names(name: str) -> None:
    res = _validate_module_name(name)
    assert is_ok(res)
    assert unwrap_ok(res) is None


@pytest.mark.parametrize("name", ["1bad", "has-dash", "", "class"])
def test_invalid_names(name: str) -> None:
    assert is_error(_validate_module_name(name))
