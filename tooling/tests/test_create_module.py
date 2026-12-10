import pytest

from tooling.codegen.create_module import _validate_module_name


@pytest.mark.parametrize("name", ["billing", "user_accounts", "v2"])
def test_valid_names(name: str) -> None:
    _validate_module_name(name)


@pytest.mark.parametrize("name", ["1bad", "has-dash", "", "class"])
def test_invalid_names(name: str) -> None:
    with pytest.raises(ValueError):
        _validate_module_name(name)
