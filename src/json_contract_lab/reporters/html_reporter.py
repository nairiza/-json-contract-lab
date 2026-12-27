"""Generador de dashboard HTML glassmorphic offline con escape defensivo."""

from __future__ import annotations

from html import escape
from pathlib import Path

from ..engine import AuditReport
from ..errors import InvalidFilePathError
from ..hasher import sha256_text


def _status_badge_class(status: str) -> str:
    return {
        "PASS": "badge-pass",
        "WARN": "badge-warn",
        "FAIL": "badge-fail",
    }.get(status, "badge-fail")


def render_html_report(report: AuditReport) -> str:
    """Construye un reporte HTML autocontenido (cero CDN externos) con estetica glassmorphic."""
    status = report.score.status
    badge_cls = _status_badge_class(status)

    if report.issues:
        rows_html = []
        for idx, issue in enumerate(report.issues, start=1):
            sev_cls = "sev-error" if issue.severity == "error" else "sev-warn"
            rows_html.append(
                "<tr>"
                f"<td>{idx}</td>"
                f"<td><span class='pill {sev_cls}'>{escape(issue.severity.upper())}</span></td>"
                f"<td><code>{escape(issue.code)}</code></td>"
                f"<td><code>{escape(issue.path)}</code></td>"
                f"<td>{escape(issue.message)}</td>"
                f"<td><code>{escape(issue.expected)}</code></td>"
                f"<td><code>{escape(issue.actual)}</code></td>"
                "</tr>"
            )
        issues_section = (
            "<div class='table-wrap'><table>"
            "<thead><tr>"
            "<th>#</th><th>Nivel</th><th>Codigo</th><th>Ruta</th>"
            "<th>Detalle</th><th>Esperado</th><th>Recibido</th>"
            "</tr></thead>"
            f"<tbody>{''.join(rows_html)}</tbody>"
            "</table></div>"
        )
    else:
        issues_section = (
            "<div class='empty-ok'>Sin desviaciones detectadas. "
            "Todos los nodos cumplen el contrato.</div>"
        )

    return f"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Auditoria JSON | {escape(report.contract_name)}</title>
  <style>
    :root {{
      --bg-deep: #141726;
      --bg-mid: #1e2338;
      --glass: rgba(164, 178, 212, 0.11);
      --glass-border: rgba(196, 186, 232, 0.24);
      --text-main: #edf1fb;
      --text-muted: #b2bdd6;
      --accent-blue: #9cb4e8;
      --accent-purple: #b8a4e3;
      --pass: #7cd4b0;
      --warn: #e9c983;
      --fail: #ec92a3;
    }}
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      font-family: system-ui, -apple-system, "Segoe UI", sans-serif;
      color: var(--text-main);
      background:
        radial-gradient(circle at 15% 20%, rgba(156, 180, 232, 0.22), transparent 42%),
        radial-gradient(circle at 85% 15%, rgba(184, 164, 227, 0.22), transparent 45%),
        linear-gradient(155deg, var(--bg-deep), var(--bg-mid));
      min-height: 100vh;
      padding: 2rem 1.25rem;
    }}
    .container {{ max-width: 1080px; margin: 0 auto; display: grid; gap: 1.25rem; }}
    .glass {{
      background: var(--glass);
      border: 1px solid var(--glass-border);
      border-radius: 18px;
      backdrop-filter: blur(14px);
      -webkit-backdrop-filter: blur(14px);
      padding: 1.4rem;
      box-shadow: 0 12px 32px rgba(8, 10, 20, 0.35);
    }}
    .header {{
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: center;
      gap: 1rem;
    }}
    .eyebrow {{
      font-size: 0.78rem;
      letter-spacing: 0.14em;
      text-transform: uppercase;
      color: var(--accent-blue);
      margin-bottom: 0.3rem;
    }}
    h1 {{ font-size: 1.6rem; font-weight: 650; }}
    .meta {{ color: var(--text-muted); font-size: 0.9rem; margin-top: 0.25rem; }}
    .badge {{
      padding: 0.5rem 1.1rem;
      border-radius: 999px;
      font-weight: 700;
      letter-spacing: 0.08em;
      font-size: 0.9rem;
      border: 1px solid currentColor;
    }}
    .badge-pass {{ color: var(--pass); background: rgba(124, 212, 176, 0.14); }}
    .badge-warn {{ color: var(--warn); background: rgba(233, 201, 131, 0.14); }}
    .badge-fail {{ color: var(--fail); background: rgba(236, 146, 163, 0.14); }}
    .grid-4 {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
      gap: 1rem;
    }}
    .kpi {{ text-align: center; }}
    .kpi-label {{ color: var(--text-muted); font-size: 0.82rem; text-transform: uppercase; }}
    .kpi-value {{ font-size: 2rem; font-weight: 700; margin-top: 0.35rem; color: var(--accent-purple); }}
    .section-title {{
      font-size: 1rem;
      font-weight: 600;
      color: var(--accent-blue);
      margin-bottom: 0.9rem;
    }}
    .hashes {{ display: grid; gap: 0.65rem; font-size: 0.86rem; }}
    .hash-row {{
      display: grid;
      grid-template-columns: 150px 1fr;
      gap: 0.75rem;
      align-items: center;
      padding: 0.55rem 0.75rem;
      border-radius: 10px;
      background: rgba(14, 18, 32, 0.45);
    }}
    .hash-label {{ color: var(--text-muted); font-weight: 600; }}
    code {{
      font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
      font-size: 0.82rem;
      word-break: break-all;
      color: #dbe4ff;
    }}
    .table-wrap {{ overflow-x: auto; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 0.88rem; }}
    th, td {{
      text-align: left;
      padding: 0.7rem 0.65rem;
      border-bottom: 1px solid rgba(196, 186, 232, 0.15);
      vertical-align: top;
    }}
    th {{ color: var(--accent-blue); font-size: 0.78rem; text-transform: uppercase; }}
    .pill {{
      display: inline-block;
      padding: 0.18rem 0.55rem;
      border-radius: 999px;
      font-size: 0.74rem;
      font-weight: 700;
    }}
    .sev-error {{ color: var(--fail); background: rgba(236, 146, 163, 0.16); }}
    .sev-warn {{ color: var(--warn); background: rgba(233, 201, 131, 0.16); }}
    .empty-ok {{
      padding: 1rem;
      border-radius: 12px;
      background: rgba(124, 212, 176, 0.12);
      color: var(--pass);
      text-align: center;
      font-weight: 600;
    }}
    @media (max-width: 640px) {{
      .hash-row {{ grid-template-columns: 1fr; gap: 0.25rem; }}
    }}
  </style>
</head>
<body>
  <main class="container">
    <section class="glass header">
      <div>
        <p class="eyebrow">json-contract-lab &bull; Offline SHA-256 Audit</p>
        <h1>{escape(report.contract_name)}</h1>
        <p class="meta">Auditado UTC: {escape(report.audited_at_utc)}</p>
      </div>
      <span class="badge {badge_cls}">{escape(status)} &bull; {report.score.score}/100</span>
    </section>

    <section class="grid-4">
      <article class="glass kpi">
        <div class="kpi-label">Puntaje</div>
        <div class="kpi-value">{report.score.score}</div>
      </article>
      <article class="glass kpi">
        <div class="kpi-label">Nodos Revisados</div>
        <div class="kpi-value">{report.nodes_checked}</div>
      </article>
      <article class="glass kpi">
        <div class="kpi-label">Errores</div>
        <div class="kpi-value">{report.score.error_count}</div>
      </article>
      <article class="glass kpi">
        <div class="kpi-label">Advertencias</div>
        <div class="kpi-value">{report.score.warning_count}</div>
      </article>
    </section>

    <section class="glass">
      <h2 class="section-title">Trazabilidad e Integridad Criptografica (SHA-256)</h2>
      <div class="hashes">
        <div class="hash-row">
          <span class="hash-label">Datos ({escape(report.data_source)})</span>
          <code>{escape(report.data_sha256)}</code>
        </div>
        <div class="hash-row">
          <span class="hash-label">Contrato ({escape(report.contract_source)})</span>
          <code>{escape(report.contract_sha256)}</code>
        </div>
        <div class="hash-row">
          <span class="hash-label">Sello del Reporte</span>
          <code>{escape(report.report_sha256)}</code>
        </div>
      </div>
    </section>

    <section class="glass">
      <h2 class="section-title">Hallazgos de Validacion ({report.score.total_issues})</h2>
      {issues_section}
    </section>
  </main>
</body>
</html>
"""


def write_html_report(report: AuditReport, output_path: str | Path) -> tuple[Path, str]:
    """Guarda el dashboard HTML offline en disco y devuelve la ruta con su SHA-256."""
    if not output_path or not str(output_path).strip():
        raise InvalidFilePathError("La ruta de salida para el reporte HTML no puede estar vacia.")

    target = Path(output_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    content = render_html_report(report)
    target.write_text(content, encoding="utf-8")
    return target, sha256_text(content)
