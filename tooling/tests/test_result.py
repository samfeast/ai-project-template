from dataclasses import dataclass

from tooling.types.result import Error


@dataclass(frozen=True, kw_only=True)
class CodedError(Error):
    error_code: str
    path: str


def test_subclass_fields_are_accessible() -> None:
    err = CodedError(error_message="boom", error_code="E001", path="app")
    assert err.error_message == "boom"
    assert err.error_code == "E001"


def test_metadata_lists_subclass_fields_only() -> None:
    err = CodedError(error_message="boom", error_code="E001", path="app")
    assert err.metadata == {"error_code": "E001", "path": "app"}


def test_metadata_is_empty_without_extra_fields() -> None:
    assert Error(error_message="boom").metadata == {}
