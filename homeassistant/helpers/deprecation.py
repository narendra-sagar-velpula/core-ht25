"""Deprecation helpers for Home Assistant."""

from __future__ import annotations

import functools
import inspect
import logging
from contextlib import suppress
from enum import IntEnum, IntFlag, StrEnum, _EnumDict, EnumMeta
from typing import Any, NamedTuple, TypeVar, Generic, Callable, Optional, ParamSpec

_ObjectT = TypeVar("_ObjectT")
_P = ParamSpec("_P")
_R = TypeVar("_R")
T = TypeVar("T")
TEnum = TypeVar("TEnum", StrEnum, IntEnum, IntFlag)


# -------------------------
# Deprecated substitute decorator
# -------------------------
def deprecated_substitute(func: Callable[..., _ObjectT]) -> Callable[..., _ObjectT]:
    """Help migrate properties to new names."""

    substitute_name = "_deprecated_substitute"  # placeholder, replace as needed

    def decorator(func: Callable[[_ObjectT], Any]) -> Callable[[_ObjectT], Any]:
        def func_wrapper(self: _ObjectT) -> Any:
            if hasattr(self, substitute_name):
                warnings = getattr(func, "_deprecated_substitute_warnings", {})
                module_name = self.__module__
                if not warnings.get(module_name):
                    logger = logging.getLogger(module_name)
                    logger.warning(
                        (
                            "'%s' is deprecated. Please rename '%s' to "
                            "'%s' in '%s' to ensure future support."
                        ),
                        substitute_name,
                        substitute_name,
                        func.__name__,
                        inspect.getfile(self.__class__),
                    )
                    warnings[module_name] = True
                    setattr(func, "_deprecated_substitute_warnings", warnings)
                return getattr(self, substitute_name)
            return func(self)

        return func_wrapper

    return decorator


# -------------------------
# Deprecated function decorator
# -------------------------
def deprecated_function(
    replacement: str, *, breaks_in_ha_version: Optional[str] = None
) -> Callable[[Callable[_P, _R]], Callable[_P, _R]]:
    """Mark function as deprecated."""

    def deprecated_decorator(func: Callable[_P, _R]) -> Callable[_P, _R]:
        @functools.wraps(func)
        def deprecated_func(*args: _P.args, **kwargs: _P.kwargs) -> _R:
            _print_deprecation_warning(
                func, replacement, "function", "called", breaks_in_ha_version
            )
            return func(*args, **kwargs)

        return deprecated_func

    return deprecated_decorator


def _print_deprecation_warning(obj: Any, replacement: str, description: str, verb: str,
                               breaks_in_ha_version: Optional[str]):
    logger = logging.getLogger(obj.__module__)
    msg = f"The deprecated {description} {obj} was {verb}. Use {replacement} instead."
    if breaks_in_ha_version:
        msg += f" Will be removed in HA Core {breaks_in_ha_version}."
    logger.warning(msg)


# -------------------------
# Deprecated constant classes
# -------------------------
class DeprecatedConstant(NamedTuple, Generic[T]):
    name: str
    value: T
    replacement: Optional[str] = None


class DeprecatedConstantEnum(NamedTuple, Generic[TEnum]):
    name: str
    value: TEnum
    replacement: Optional[str] = None


class DeferredDeprecatedAlias(Generic[T]):
    """Deferred evaluation of deprecated alias."""
    def __init__(self, value_fn: Callable[[], T], replacement: Optional[str] = None,
                 breaks_in_ha_version: Optional[str] = None):
        self._value_fn = value_fn
        self.replacement = replacement
        self.breaks_in_ha_version = breaks_in_ha_version

    @property
    def value(self) -> T:
        return self._value_fn()


# -------------------------
# Enum with deprecated members
# -------------------------
class EnumWithDeprecatedMembers(EnumMeta):
    """Enum with deprecated members."""

    def __new__(mcs, cls, bases, classdict: _EnumDict, *, deprecated: dict[str, tuple[str, str]] = {}, **kwds):
        classdict["__deprecated__"] = deprecated
        return super().__new__(mcs, cls, bases, classdict, **kwds)

    def __getattribute__(cls, name: str) -> Any:
        deprecated = super().__getattribute__("__deprecated__")
        if name in deprecated:
            _print_deprecation_warning(
                f"{cls.__name__}.{name}",
                deprecated[name][0],
                "enum member",
                "used",
                deprecated[name][1]
            )
        return super().__getattribute__(name)
