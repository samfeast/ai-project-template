"""
Domain-specific error types for tooling, used to pass structured error
information back to the caller.

Every subclass must be decorated with @dataclass(frozen=True, kw_only=True).
For example:

    @dataclass(frozen=True, kw_only=True)
    class HttpError(Error):
        status_code: int

    return HttpError(error_message="HttpError", status_code=404)

"""

from dataclasses import dataclass

from tooling.types.result import Error


@dataclass(frozen=True, kw_only=True)
class ValidationError(Error):
    pass
