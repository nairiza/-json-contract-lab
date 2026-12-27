"""Motor orquestador de auditoria de contratos JSON con trazabilidad SHA-256."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .hasher import sha256_text
from .inference import infer_contract
from .loader import load_json_file
from .scorer import AuditScore, compute_score
from .type_checker import ValidationIssue
from .validator import validate_payload


@dataclass(frozen=True)
class AuditReport:
    """Resultado integral e inmutable de una ejecucion de auditoria."""

    contract_name: str
    data_source: str
    contract_source: str
    data_sha256: str
    contract_sha256: str
    report_sha256: str
    audited_at_utc: str
    nodes_checked: int
    score: AuditScore
    issues: list[ValidationIssue]

    def to_dict(self) -> dict[str, Any]:
        return {
            "contract_name": self.contract_name,
            "data_source": self.data_source,
            "contract_source": self.contract_source,
            "integrity": {
                "algorithm": "SHA-256",
                "data_sha256": self.data_sha256,
                "contract_sha256": self.contract_sha256,
                "report_sha256": self.report_sha256,
            },
            "audited_at_utc": self.audited_at_utc,
            "nodes_checked": self.nodes_checked,
            "summary": self.score.to_dict(),
            "issues": [issue.to_dict() for issue in self.issues],
        }


class AuditEngine:
    """Coordina carga defensiva, inferencia, validacion, puntaje y sellado SHA-256."""

    def audit_data(
        self,
        data: Any,
        contract: dict[str, Any],
        *,
        data_source: str = "<memory>",
        contract_source: str = "<memory>",
        data_sha256: str | None = None,
        contract_sha256: str | None = None,
    ) -> AuditReport:
        issues, nodes_checked = validate_payload(data, contract)
        score = compute_score(issues)

        d_hash = data_sha256 or sha256_text(json.dumps(data, sort_keys=True, ensure_ascii=False))
        c_hash = contract_sha256 or sha256_text(
            json.dumps(contract, sort_keys=True, ensure_ascii=False)
        )
        timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        contract_name = str(contract.get("name", "unnamed-contract"))

        seal_payload = json.dumps(
            {
                "contract_name": contract_name,
                "data_sha256": d_hash,
                "contract_sha256": c_hash,
                "nodes_checked": nodes_checked,
                "summary": score.to_dict(),
                "issues": [i.to_dict() for i in issues],
            },
            sort_keys=True,
            ensure_ascii=False,
        )
        report_hash = sha256_text(seal_payload)

        return AuditReport(
            contract_name=contract_name,
            data_source=data_source,
            contract_source=contract_source,
            data_sha256=d_hash,
            contract_sha256=c_hash,
            report_sha256=report_hash,
            audited_at_utc=timestamp,
            nodes_checked=nodes_checked,
            score=score,
            issues=issues,
        )

    def audit_files(self, data_path: str | Path, contract_path: str | Path) -> AuditReport:
        data, data_hash = load_json_file(data_path)
        contract, contract_hash = load_json_file(contract_path)
        return self.audit_data(
            data,
            contract,
            data_source=str(data_path),
            contract_source=str(contract_path),
            data_sha256=data_hash,
            contract_sha256=contract_hash,
        )

    def infer_from_file(self, data_path: str | Path, name: str | None = None) -> tuple[dict[str, Any], str]:
        data, data_hash = load_json_file(data_path)
        contract_name = name or Path(data_path).stem
        contract = infer_contract(data, name=contract_name)
        return contract, data_hash
