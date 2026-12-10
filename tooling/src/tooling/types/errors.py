"""
Domain-specific error types for tooling, used to pass structured error
information back to the caller.

For example:

    class HttpError(Error):
        status_code: int

    return HttpError(error_message="HttpError", status_code=404)

"""
