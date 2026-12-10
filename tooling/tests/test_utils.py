import pytest

from tooling.types.result import is_error, is_ok, unwrap_ok
from tooling.utils import validate_module_name, validate_package_name


@pytest.mark.parametrize("name", ["billing", "user_accounts", "v2", "oauth2_tokens"])
def test_valid_names(name: str) -> None:
    res = validate_module_name(name)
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
    assert is_error(validate_module_name(name))


def test_package_name_errors_name_the_kind() -> None:
    res = validate_package_name("Bad")
    assert is_error(res)
    assert res.error_message.startswith("Invalid package name 'Bad'")


def test_module_name_errors_name_the_kind() -> None:
    res = validate_module_name("Bad")
    assert is_error(res)
    assert res.error_message.startswith("Invalid module name 'Bad'")
