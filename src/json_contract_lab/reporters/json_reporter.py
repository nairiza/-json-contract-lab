"""Exportador de reportes de auditoria en formato JSON determinista."""

from __future__ import annotations

import json
from pathlib import Path

from ..engine import AuditReport
from ..errors import InvalidFilePathError
from ..hasher import sha256_text


def render_json_report(report: AuditReport) -> str:
    """Serializa el reporte de auditoria en JSON UTF-8 formateado."""
    return json.dumps(report.to_dict(), indent=2, ensure_ascii=False) + "\n"


def write_json_report(report: AuditReport, output_path: str | Path) -> tuple[Path, str]:
    """Escribe el reporte JSON en disco y devuelve la ruta junto a su SHA-256."""
    if not output_path or not str(output_path).strip():
        raise InvalidFilePathError("La ruta de salida para el reporte JSON no puede estar vacia.")

    target = Path(output_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    content = render_json_report(report)
    target.write_text(content, encoding="utf-8")
    return target, sha256_text(content)
