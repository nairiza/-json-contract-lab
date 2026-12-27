"""Inferencia automatica de contratos JSON a partir de muestras reales."""

from __future__ import annotations

from typing import Any

from .errors import InvalidContractError


def detect_json_type(value: Any) -> str:
    """Identifica el tipo JSON estricto distinguiendo booleanos de enteros."""
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, int):
        return "integer"
    if isinstance(value, float):
        return "number"
    if isinstance(value, str):
        return "string"
    if isinstance(value, list):
        return "array"
    if isinstance(value, dict):
        return "object"
    raise InvalidContractError(f"Tipo de dato no soportado en JSON: {type(value).__name__}")


def _infer_object_array(items: list[dict[str, Any]]) -> dict[str, Any]:
    """Combina llaves de una lista de objetos marcando como requeridas las comunes."""
    all_keys: set[str] = set()
    for item in items:
        all_keys.update(item.keys())

    required_keys = sorted(k for k in all_keys if all(k in item for item in items))
    properties: dict[str, Any] = {}

    for key in sorted(all_keys):
        values = [item[key] for item in items if key in item]
        non_null = [v for v in values if v is not None]
        has_null = any(v is None for v in values)

        if not non_null:
            properties[key] = {"type": "null", "nullable": True}
        else:
            node = infer_node(non_null[0])
            if has_null:
                node["nullable"] = True
            properties[key] = node

    return {
        "type": "object",
        "required": required_keys,
        "allow_additional": False,
        "properties": properties,
    }


def infer_node(value: Any) -> dict[str, Any]:
    """Construye recursivamente el esquema de contrato para un nodo JSON."""
    dtype = detect_json_type(value)

    if dtype == "object":
        return {
            "type": "object",
            "required": sorted(value.keys()),
            "allow_additional": False,
            "properties": {k: infer_node(v) for k, v in sorted(value.items())},
        }

    if dtype == "array":
        if not value:
            return {"type": "array", "min_items": 0, "items": {"type": "any"}}
        if all(isinstance(elem, dict) for elem in value):
            return {"type": "array", "min_items": 0, "items": _infer_object_array(value)}

        types = sorted({detect_json_type(elem) for elem in value})
        if len(types) == 1:
            return {"type": "array", "min_items": 0, "items": infer_node(value[0])}
        return {"type": "array", "min_items": 0, "items": {"type": types}}

    return {"type": dtype, "nullable": dtype == "null"}


def infer_contract(data: Any, name: str = "inferred-contract") -> dict[str, Any]:
    """Genera un contrato JSON completo versionado listo para auditoria."""
    if not isinstance(name, str) or not name.strip():
        raise InvalidContractError("El nombre del contrato inferido no puede estar vacio.")
    return {
        "contract_version": "1.0",
        "name": name.strip(),
        "root": infer_node(data),
    }
