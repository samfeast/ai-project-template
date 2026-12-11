import keyword
import re

from tooling.types.errors import ValidationError
from tooling.types.result import Ok, Result

SNAKE_CASE_PATTERN = re.compile(r"[a-z][a-z0-9]*(_[a-z0-9]+)*")


def validate_module_name(module_name: str) -> Result[None, ValidationError]:
    return _validate_snake_case_name(name=module_name, kind="module")


def validate_package_name(package_name: str) -> Result[None, ValidationError]:
    return _validate_snake_case_name(name=package_name, kind="package")


def _validate_snake_case_name(*, name: str, kind: str) -> Result[None, ValidationError]:
    if not SNAKE_CASE_PATTERN.fullmatch(name):
        return ValidationError(
            error_message=f"Invalid {kind} name {name!r}: must be lowercase snake_case "
            "(lowercase letters, digits and single underscores, starting with a letter)"
        )
    if keyword.iskeyword(name):
        return ValidationError(
            error_message=f"Invalid {kind} name {name!r}: reserved Python keyword"
        )

    return Ok(None)
