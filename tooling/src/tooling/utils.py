import keyword
import re

from tooling.types.errors import ValidationError
from tooling.types.result import Ok, Result

MODULE_NAME_PATTERN = re.compile(r"[a-z][a-z0-9]*(_[a-z0-9]+)*")


def validate_module_name(module_name: str) -> Result[None, ValidationError]:
    if not MODULE_NAME_PATTERN.fullmatch(module_name):
        return ValidationError(
            error_message=f"Invalid module name {module_name!r}: must be lowercase snake_case "
            "(lowercase letters, digits and single underscores, starting with a letter)"
        )
    if keyword.iskeyword(module_name):
        return ValidationError(
            error_message=f"Invalid module name {module_name!r}: reserved Python keyword"
        )

    return Ok(None)
