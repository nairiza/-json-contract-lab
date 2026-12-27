"""Utilidades de auditoria e integridad criptografica con SHA-256."""

from __future__ import annotations

import hashlib
from pathlib import Path

from .errors import InvalidFilePathError

CHUNK_SIZE = 65536


def sha256_bytes(payload: bytes) -> str:
    """Calcula el digest SHA-256 hexadecimal en minusculas de un bloque de bytes."""
    if not isinstance(payload, (bytes, bytearray)):
        raise TypeError("Se esperaba un objeto bytes para calcular SHA-256.")
    return hashlib.sha256(payload).hexdigest()


def sha256_text(content: str) -> str:
    """Calcula el digest SHA-256 de una cadena UTF-8."""
    if not isinstance(content, str):
        raise TypeError("Se esperaba una cadena de texto para calcular SHA-256.")
    return sha256_bytes(content.encode("utf-8"))


def sha256_file(path: str | Path) -> str:
    """Calcula el digest SHA-256 leyendo el archivo por bloques sin saturar memoria."""
    if not path or not str(path).strip():
        raise InvalidFilePathError("La ruta del archivo no puede estar vacia.")
    resolved = Path(path)
    if not resolved.exists() or not resolved.is_file():
        raise InvalidFilePathError(f"Archivo no encontrado o invalido: {resolved}")

    digest = hashlib.sha256()
    with resolved.open("rb") as handle:
        while chunk := handle.read(CHUNK_SIZE):
            digest.update(chunk)
    return digest.hexdigest()
