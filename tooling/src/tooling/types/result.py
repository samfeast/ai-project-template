from dataclasses import dataclass, fields
from typing import TypeIs, dataclass_transform

type Result[T, E: Error] = Ok[T] | E


# Always read the value with unwrap_ok(), never ._value
@dataclass(frozen=True, slots=True)
class Ok[T]:
    _value: T


@dataclass_transform(frozen_default=True, kw_only_default=True)
@dataclass(frozen=True, kw_only=True)
class Error:
    error_message: str

    def __init_subclass__(cls) -> None:
        super().__init_subclass__()
        dataclass(frozen=True, kw_only=True)(cls)

    @property
    def metadata(self) -> dict[str, object]:
        return {f.name: getattr(self, f.name) for f in fields(self) if f.name != "error_message"}


def is_ok[T, E: Error](result: Result[T, E]) -> TypeIs[Ok[T]]:
    return isinstance(result, Ok)


def is_error[T, E: Error](result: Result[T, E]) -> TypeIs[E]:
    return isinstance(result, Error)


def unwrap_ok[T](result: Ok[T]) -> T:
    return result._value  # noqa: SLF001
