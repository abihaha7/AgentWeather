"""Track models exposed by compatibility-only bundle inspection."""

from __future__ import annotations

import weakref
import inspect
import dis
from collections.abc import Mapping
from functools import partial
from types import FunctionType, MethodType, ModuleType
from typing import Any

import numpy as np
import pandas as pd


_MARKER = "_agentweather_inspection_only"
_REFERENCES: dict[int, weakref.ReferenceType[Any]] = {}


def _dependencies(root: Any):
    seen: dict[int, Any] = {}
    pending = [root]
    while pending:
        value = pending.pop()
        if value is None or isinstance(
            value, (str, bytes, int, float, bool, type, ModuleType,
                    np.ndarray, pd.DataFrame, pd.Series),
        ):
            continue
        if id(value) in seen:
            continue
        seen[id(value)] = value
        yield value
        if isinstance(value, partial):
            pending.extend((value.func, value.args, value.keywords, vars(value)))
        elif isinstance(value, weakref.ReferenceType):
            pending.append(value())
        elif isinstance(value, MethodType):
            pending.extend((value.__self__, value.__func__))
        elif isinstance(value, FunctionType):
            if (value.__module__ or "").split(".")[0] in {
                "sklearn", "numpy", "scipy", "tensorflow", "keras",
            }:
                continue
            pending.extend((vars(value), value.__defaults__, value.__kwdefaults__))
            pending.extend(
                value.__globals__[name]
                for name in value.__code__.co_names
                if name in value.__globals__
            )
            instructions = tuple(dis.get_instructions(value))
            for index, instruction in enumerate(instructions):
                if instruction.opname not in ("LOAD_GLOBAL", "LOAD_NAME"):
                    continue
                dependency = value.__globals__.get(instruction.argval)
                for next_instruction in instructions[index + 1:]:
                    if next_instruction.opname not in ("LOAD_ATTR", "LOAD_METHOD"):
                        break
                    if not isinstance(dependency, (type, ModuleType)):
                        break
                    dependency = inspect.getattr_static(dependency, next_instruction.argval, None)
                    pending.append(dependency)
            for cell in value.__closure__ or ():
                try:
                    pending.append(cell.cell_contents)
                except ValueError:
                    continue
        elif isinstance(value, Mapping):
            pending.extend(value.keys())
            pending.extend(value.values())
        elif isinstance(value, (list, tuple, set, frozenset)):
            pending.extend(value)
        else:
            if hasattr(value, "__dict__"):
                pending.extend(vars(value).values())
            if type(value).__module__.split(".")[0] not in {
                "sklearn", "numpy", "scipy", "tensorflow", "keras", "builtins",
            }:
                for method_name in ("predict", "predict_proba", "predict_with_context", "transform", "__call__"):
                    method = inspect.getattr_static(type(value), method_name, None)
                    if isinstance(method, (staticmethod, classmethod)):
                        method = method.__func__
                    if isinstance(method, FunctionType):
                        pending.append(method)
                        for name in method.__code__.co_names:
                            dependency = inspect.getattr_static(type(value), name, None)
                            if isinstance(dependency, (staticmethod, classmethod)):
                                dependency = dependency.__func__
                            if isinstance(dependency, property):
                                dependency = dependency.fget
                            if dependency is not None and not isinstance(dependency, type):
                                pending.append(dependency)
            for cls in type(value).__mro__:
                slots = cls.__dict__.get("__slots__", ())
                if isinstance(slots, str):
                    slots = (slots,)
                for name in slots:
                    if name.startswith("__") and not name.endswith("__"):
                        name = f"_{cls.__name__.lstrip('_')}{name}"
                    if name not in ("__dict__", "__weakref__") and hasattr(value, name):
                        pending.append(getattr(value, name))


def mark_inspection_models(model: Any) -> None:
    """Mark exposed model objects and their nested estimators as inspection-only."""
    for value in _dependencies(model):
        if not any(callable(getattr(value, name, None)) for name in ("predict", "predict_proba")):
            continue
        try:
            object.__setattr__(value, _MARKER, True)
        except (AttributeError, TypeError):
            try:
                key = id(value)
                _REFERENCES[key] = weakref.ref(
                    value, lambda _ref, key=key: _REFERENCES.pop(key, None),
                )
            except TypeError as exc:
                raise ValueError(
                    "Inspection-only provenance cannot be retained for this model"
                ) from exc


def contains_inspection_model(model: Any) -> bool:
    for value in _dependencies(model):
        if getattr(value, _MARKER, False):
            return True
        reference = _REFERENCES.get(id(value))
        if reference is not None and reference() is value:
            return True
    return False


def require_operational_model(model: Any) -> None:
    if contains_inspection_model(model):
        raise ValueError("Inspection-only models cannot be used operationally")
