"""Result[T, E] minimalista, sin dependencia externa (SPEC-S02-A3, convencion
CDAID v2 para codigo nuevo en capas). Se usa donde el fallo es un resultado de
negocio esperado (p. ej. "darktable no esta instalado"), no una excepcion — el
llamador queda obligado a manejar ambos caminos en vez de un try/except
implicito que puede olvidarse."""

from dataclasses import dataclass
from typing import Generic, TypeVar

T = TypeVar("T")
E = TypeVar("E")


@dataclass(frozen=True)
class Success(Generic[T]):
    valor: T

    def is_ok(self) -> bool:
        return True


@dataclass(frozen=True)
class Failure(Generic[E]):
    error: E

    def is_ok(self) -> bool:
        return False


Result = Success[T] | Failure[E]
