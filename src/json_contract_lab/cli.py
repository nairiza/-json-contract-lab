"""Interfaz de linea de comandos offline para auditar e inferir contratos JSON."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Sequence

from . import __version__
from .engine import AuditEngine
from .errors import ContractLabError
from .hasher import sha256_text
from .reporters import render_console_report, write_html_report, write_json_report


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="json-contract-lab",
        description="Auditor offline de contratos JSON con trazabilidad criptografica SHA-256.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")

    subparsers = parser.add_subparsers(dest="command", required=True)

    audit_cmd = subparsers.add_parser("audit", help="Audita un archivo JSON contra un contrato.")
    audit_cmd.add_argument("--data", required=True, help="Ruta al archivo JSON de datos.")
    audit_cmd.add_argument("--contract", required=True, help="Ruta al archivo JSON de contrato.")
    audit_cmd.add_argument("--json-out", help="Ruta opcional para exportar el reporte JSON.")
    audit_cmd.add_argument("--html-out", help="Ruta opcional para exportar el dashboard HTML.")
    audit_cmd.add_argument(
        "--strict",
        action="store_true",
        help="Devuelve codigo de salida no cero tambien ante advertencias (WARN).",
    )

    infer_cmd = subparsers.add_parser(
        "infer", help="Infiere un contrato JSON base a partir de una muestra."
    )
    infer_cmd.add_argument("--data", required=True, help="Ruta al archivo JSON de muestra.")
    infer_cmd.add_argument("--out", required=True, help="Ruta de salida para el contrato JSON.")
    infer_cmd.add_argument("--name", help="Nombre personalizado del contrato.")

    return parser


def _run_audit(args: argparse.Namespace) -> int:
    engine = AuditEngine()
    report = engine.audit_files(args.data, args.contract)
    print(render_console_report(report))

    if args.json_out:
        out_path, out_hash = write_json_report(report, args.json_out)
        print(f"[JSON] Guardado en {out_path} (SHA-256: {out_hash})")

    if args.html_out:
        out_path, out_hash = write_html_report(report, args.html_out)
        print(f"[HTML] Guardado en {out_path} (SHA-256: {out_hash})")

    if report.score.status == "FAIL":
        return 1
    if report.score.status == "WARN" and args.strict:
        return 1
    return 0


def _run_infer(args: argparse.Namespace) -> int:
    engine = AuditEngine()
    contract, source_hash = engine.infer_from_file(args.data, name=args.name)
    target = Path(args.out)
    target.parent.mkdir(parents=True, exist_ok=True)
    serialized = json.dumps(contract, indent=2, ensure_ascii=False) + "\n"
    target.write_text(serialized, encoding="utf-8")
    out_hash = sha256_text(serialized)

    print(f"[OK] Contrato inferido: {contract['name']}")
    print(f"     Origen  : {args.data} (SHA-256: {source_hash})")
    print(f"     Destino : {target} (SHA-256: {out_hash})")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        if args.command == "audit":
            return _run_audit(args)
        if args.command == "infer":
            return _run_infer(args)
        parser.error("Subcomando no reconocido.")
        return 2
    except ContractLabError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
