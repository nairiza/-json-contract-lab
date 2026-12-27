"""Calculo de puntaje de cumplimiento y clasificacion de riesgo para auditorias."""

from __future__ import annotations

from dataclasses import asdict, dataclass

from .type_checker import ValidationIssue

ERROR_PENALTY = 15
WARNING_PENALTY = 5


@dataclass(frozen=True)
class AuditScore:
    """Resumen cuantitativo de cumplimiento contractual."""

    score: int
    status: str
    error_count: int
    warning_count: int
    total_issues: int

    def to_dict(self) -> dict[str, int | str]:
        return asdict(self)


def compute_score(issues: list[ValidationIssue]) -> AuditScore:
    """Calcula el puntaje (0-100) y estado final segun la severidad de hallazgos."""
    error_count = sum(1 for issue in issues if issue.severity == "error")
    warning_count = sum(1 for issue in issues if issue.severity == "warning")
    penalty = (error_count * ERROR_PENALTY) + (warning_count * WARNING_PENALTY)
    score = max(0, 100 - penalty)

    if error_count > 0 or score < 70:
        status = "FAIL"
    elif warning_count > 0:
        status = "WARN"
    else:
        status = "PASS"

    return AuditScore(
        score=score,
        status=status,
        error_count=error_count,
        warning_count=warning_count,
        total_issues=len(issues),
    )
