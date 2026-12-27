"""Validador recursivo de estructuras JSON contra contratos declarativos."""

from __future__ import annotations

from typing import Any

from .errors import InvalidContractError
from .inference import detect_json_type
from .type_checker import (
    ValidationIssue,
    check_value_constraints,
    matches_expected_type,
    normalize_allowed_types,
)


def validate_contract_definition(contract: Any) -> dict[str, Any]:
    """Comprueba de forma defensiva que el contrato tenga raiz y estructura valida."""
    if not isinstance(contract, dict):
        raise InvalidContractError("El contrato debe ser un objeto JSON en la raiz.")
    root = contract.get("root")
    if not isinstance(root, dict) or "type" not in root:
        raise InvalidContractError("El contrato debe incluir un bloque 'root' con clave 'type'.")
    normalize_allowed_types(root["type"])
    return root


def _validate_node(
    value: Any,
    rule: dict[str, Any],
    path: str,
    issues: list[ValidationIssue],
    stats: dict[str, int],
) -> None:
    """Recorre y valida un nodo JSON de forma recursiva acumulando hallazgos."""
    if not isinstance(rule, dict) or "type" not in rule:
        raise InvalidContractError(f"Regla de contrato malformada en {path}.")

    stats["nodes_checked"] += 1
    allowed_types = normalize_allowed_types(rule["type"])
    nullable = bool(rule.get("nullable", False))
    actual_type = detect_json_type(value)

    if not matches_expected_type(value, allowed_types, nullable=nullable):
        expected_label = "|".join(allowed_types) + ("|null" if nullable else "")
        issues.append(
            ValidationIssue(
                path=path,
                code="TYPE_MISMATCH",
                severity="error",
                message=f"Tipo incompatible: se esperaba '{expected_label}' y llego '{actual_type}'.",
                expected=expected_label,
                actual=actual_type,
            )
        )
        return

    if value is None:
        return

    issues.extend(check_value_constraints(value, rule, path))

    if actual_type == "object":
        required = rule.get("required", [])
        properties = rule.get("properties", {})
        allow_additional = bool(rule.get("allow_additional", True))

        if not isinstance(required, list) or not isinstance(properties, dict):
            raise InvalidContractError(f"Definicion de objeto invalida en {path}.")

        for req_key in required:
            if req_key not in value:
                issues.append(
                    ValidationIssue(
                        path=f"{path}.{req_key}",
                        code="MISSING_REQUIRED_KEY",
                        severity="error",
                        message=f"Falta la clave obligatoria '{req_key}'.",
                        expected="clave presente",
                        actual="ausente",
                    )
                )

        for key, prop_rule in properties.items():
            if key in value:
                _validate_node(value[key], prop_rule, f"{path}.{key}", issues, stats)

        if not allow_additional:
            allowed_keys = set(properties.keys()) | set(required)
            for extra_key in sorted(set(value.keys()) - allowed_keys):
                issues.append(
                    ValidationIssue(
                        path=f"{path}.{extra_key}",
                        code="UNEXPECTED_KEY",
                        severity="warning",
                        message=f"Clave adicional no declarada en el contrato: '{extra_key}'.",
                        expected="no permitida",
                        actual=extra_key,
                    )
                )

    elif actual_type == "array":
        min_items = rule.get("min_items")
        max_items = rule.get("max_items")
        if min_items is not None and len(value) < int(min_items):
            issues.append(
                ValidationIssue(
                    path=path,
                    code="ARRAY_TOO_SHORT",
                    severity="error",
                    message=f"El arreglo tiene {len(value)} elementos; minimo requerido: {min_items}.",
                    expected=f">= {min_items}",
                    actual=str(len(value)),
                )
            )
        if max_items is not None and len(value) > int(max_items):
            issues.append(
                ValidationIssue(
                    path=path,
                    code="ARRAY_TOO_LONG",
                    severity="warning",
                    message=f"El arreglo tiene {len(value)} elementos; maximo permitido: {max_items}.",
                    expected=f"<= {max_items}",
                    actual=str(len(value)),
                )
            )

        item_rule = rule.get("items")
        if item_rule is not None:
            for index, element in enumerate(value):
                _validate_node(element, item_rule, f"{path}[{index}]", issues, stats)


def validate_payload(data: Any, contract: dict[str, Any]) -> tuple[list[ValidationIssue], int]:
    """Ejecuta la validacion completa desde la raiz '$' y retorna hallazgos y nodos."""
    root_rule = validate_contract_definition(contract)
    issues: list[ValidationIssue] = []
    stats = {"nodes_checked": 0}
    _validate_node(data, root_rule, "$", issues, stats)
    return issues, stats["nodes_checked"]
