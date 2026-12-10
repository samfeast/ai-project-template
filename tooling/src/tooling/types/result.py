from dataclasses import dataclass
from typing import TypeIs, dataclass_transform

type Result[T, E: Error] = Ok[T] | E


@dataclass(frozen=True, slots=True)
class Ok[T]:
    value: T


@dataclass_transform(frozen_default=True, kw_only_default=True)
@dataclass(frozen=True, kw_only=True)
class Error(Exception):
    error_message: str

    def __post_init__(self):
        Exception.__init__(self, self.error_message)

    def __init_subclass__(cls) -> None:
        super().__init_subclass__()
        dataclass(frozen=True, kw_only=True)(cls)


def is_ok[T, E: Error](result: Result[T, E]) -> TypeIs[Ok[T]]:
    return isinstance(result, Ok)


def is_error[T, E: Error](result: Result[T, E]) -> TypeIs[E]:
    return isinstance(result, Error)


def unwrap_ok[T](result: Ok[T]) -> T:
    return result.value
