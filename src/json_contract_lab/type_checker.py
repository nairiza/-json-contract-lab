"""Modelos de hallazgos y verificacion defensiva de tipos y restricciones JSON."""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from typing import Any

from .errors import InvalidContractError
from .inference import detect_json_type

VALID_SCHEMA_TYPES = frozenset(
    {"any", "null", "boolean", "integer", "number", "string", "array", "object"}
)


@dataclass(frozen=True)
class ValidationIssue:
    """Representa una desviacion detectada entre los datos y el contrato."""

    path: str
    code: str
    severity: str
    message: str
    expected: str = ""
    actual: str = ""

    def to_dict(self) -> dict[str, str]:
        return asdict(self)


def normalize_allowed_types(raw_type: Any) -> list[str]:
    """Valida y normaliza el campo 'type' de una regla de contrato."""
    if isinstance(raw_type, str):
        types = [raw_type]
    elif isinstance(raw_type, list) and raw_type and all(isinstance(t, str) for t in raw_type):
        types = raw_type
    else:
        raise InvalidContractError(f"Definicion de tipo invalida en contrato: {raw_type!r}")

    for dtype in types:
        if dtype not in VALID_SCHEMA_TYPES:
            raise InvalidContractError(f"Tipo de contrato no reconocido: {dtype!r}")
    return types


def matches_expected_type(value: Any, allowed_types: list[str], nullable: bool = False) -> bool:
    """Evalua si un valor cumple el tipo esperado evitando la trampa bool/int de Python."""
    actual = detect_json_type(value)
    if actual == "null":
        return nullable or "null" in allowed_types or "any" in allowed_types
    if "any" in allowed_types:
        return True
    if actual in allowed_types:
        return True
    if actual == "integer" and "number" in allowed_types:
        return True
    return False


def _strict_in_enum(value: Any, enum_values: list[Any]) -> bool:
    """Compara pertenencia en enum diferenciando 1 de True y 0 de False."""
    vtype = detect_json_type(value)
    for candidate in enum_values:
        if detect_json_type(candidate) == vtype and candidate == value:
            return True
    return False


def check_value_constraints(value: Any, rule: dict[str, Any], path: str) -> list[ValidationIssue]:
    """Verifica restricciones de rango, longitud, patron regex y valores permitidos."""
    issues: list[ValidationIssue] = []
    actual_type = detect_json_type(value)

    if "enum" in rule:
        allowed_values = rule["enum"]
        if not isinstance(allowed_values, list) or not allowed_values:
            raise InvalidContractError(f"Regla 'enum' invalida en {path}: debe ser lista no vacia.")
        if not _strict_in_enum(value, allowed_values):
            issues.append(
                ValidationIssue(
                    path=path,
                    code="ENUM_MISMATCH",
                    severity="error",
                    message="El valor no pertenece al conjunto permitido por el contrato.",
                    expected=str(allowed_values),
                    actual=repr(value),
                )
            )

    if actual_type == "string":
        if "min_length" in rule and len(value) < int(rule["min_length"]):
            issues.append(
                ValidationIssue(
                    path=path,
                    code="STRING_TOO_SHORT",
                    severity="warning",
                    message=f"Longitud {len(value)} menor al minimo permitido ({rule['min_length']}).",
                    expected=f">= {rule['min_length']} chars",
                    actual=f"{len(value)} chars",
                )
            )
        if "max_length" in rule and len(value) > int(rule["max_length"]):
            issues.append(
                ValidationIssue(
                    path=path,
                    code="STRING_TOO_LONG",
                    severity="warning",
                    message=f"Longitud {len(value)} mayor al maximo permitido ({rule['max_length']}).",
                    expected=f"<= {rule['max_length']} chars",
                    actual=f"{len(value)} chars",
                )
            )
        if "pattern" in rule:
            pattern = rule["pattern"]
            if not isinstance(pattern, str) or not pattern:
                raise InvalidContractError(f"Patron regex invalido en {path}.")
            try:
                compiled = re.compile(pattern)
            except re.error as exc:
                raise InvalidContractError(f"Regex malformada en {path}: {exc}") from exc
            if not compiled.search(value):
                issues.append(
                    ValidationIssue(
                        path=path,
                        code="PATTERN_MISMATCH",
                        severity="error",
                        message="La cadena no cumple con el patron regular exigido.",
                        expected=pattern,
                        actual=value,
                    )
                )

    if actual_type in ("integer", "number"):
        if "minimum" in rule and value < rule["minimum"]:
            issues.append(
                ValidationIssue(
                    path=path,
                    code="NUMBER_BELOW_MIN",
                    severity="error",
                    message=f"Valor {value} por debajo del minimo ({rule['minimum']}).",
                    expected=f">= {rule['minimum']}",
                    actual=str(value),
                )
            )
        if "maximum" in rule and value > rule["maximum"]:
            issues.append(
                ValidationIssue(
                    path=path,
                    code="NUMBER_ABOVE_MAX",
                    severity="error",
                    message=f"Valor {value} por encima del maximo ({rule['maximum']}).",
                    expected=f"<= {rule['maximum']}",
                    actual=str(value),
                )
            )

    return issues
