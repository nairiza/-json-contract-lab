"""Cargador defensivo de archivos JSON con huella SHA-256 integrada."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .errors import EmptyInputError, InvalidFilePathError, MalformedJsonError
from .hasher import sha256_bytes


def load_json_file(file_path: str | Path) -> tuple[Any, str]:
    """Valida la ruta, calcula SHA-256 de los bytes exactos y parsea el JSON."""
    if not file_path or not str(file_path).strip():
        raise InvalidFilePathError("Debe proporcionar una ruta de archivo JSON valida.")

    target = Path(file_path)
    if not target.exists():
        raise InvalidFilePathError(f"No existe el archivo especificado: {target}")
    if not target.is_file():
        raise InvalidFilePathError(f"La ruta apunta a un directorio, no a un archivo: {target}")

    try:
        raw_bytes = target.read_bytes()
    except OSError as exc:
        raise InvalidFilePathError(f"No se pudo leer el archivo {target}: {exc}") from exc

    if not raw_bytes.strip():
        raise EmptyInputError(f"El archivo JSON esta vacio: {target}")

    digest = sha256_bytes(raw_bytes)

    try:
        raw_text = raw_bytes.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise MalformedJsonError(f"Codificacion UTF-8 invalida en {target}: {exc}") from exc

    try:
        parsed = json.loads(raw_text)
    except json.JSONDecodeError as exc:
        raise MalformedJsonError(
            f"JSON malformado en {target} (linea {exc.lineno}, columna {exc.colno}): {exc.msg}"
        ) from exc

    return parsed, digest
