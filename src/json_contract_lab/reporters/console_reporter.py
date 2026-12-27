"""Renderizador de reportes de auditoria legibles para terminal."""

from __future__ import annotations

from ..engine import AuditReport


def render_console_report(report: AuditReport) -> str:
    """Construye una vista compacta y simetrica del resultado de auditoria."""
    lines = [
        "=" * 64,
        f"  JSON-CONTRACT-LAB | AUDITORIA: {report.contract_name}",
        "=" * 64,
        f"  Estado      : {report.score.status} ({report.score.score}/100)",
        f"  Nodos       : {report.nodes_checked} revisados",
        f"  Hallazgos   : {report.score.error_count} errores | {report.score.warning_count} advertencias",
        f"  Fecha (UTC) : {report.audited_at_utc}",
        "-" * 64,
        f"  Datos       : {report.data_source}",
        f"  SHA-256     : {report.data_sha256}",
        f"  Contrato    : {report.contract_source}",
        f"  SHA-256     : {report.contract_sha256}",
        f"  Sello Rep.  : {report.report_sha256}",
        "-" * 64,
    ]

    if not report.issues:
        lines.append("  [OK] Sin desviaciones detectadas contra el contrato.")
    else:
        lines.append("  Detalle de hallazgos:")
        for idx, issue in enumerate(report.issues, start=1):
            tag = "ERR " if issue.severity == "error" else "WARN"
            lines.append(f"  {idx:02d}. [{tag}] {issue.code} en {issue.path}")
            lines.append(f"      {issue.message}")
            if issue.expected or issue.actual:
                lines.append(f"      Esperado: {issue.expected} | Recibido: {issue.actual}")

    lines.append("=" * 64)
    return "\n".join(lines)
