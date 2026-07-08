from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


def build_analysis_report(
    base_result: dict[str, Any],
    failure_layer: int | None,
    failure_height: float | None,
) -> dict[str, Any]:
    return {
        "project": "Abaqus Buildability Failure Analyzer",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "job_status": base_result["job_status"],
        "failure_detected": base_result["failure_detected"],
        "failure_step": base_result["failure_step"],
        "failure_increment": base_result["failure_increment"],
        "failure_layer": failure_layer,
        "failure_height": failure_height,
        "failure_type": base_result["failure_type"],
        "confidence_score": base_result["confidence_score"],
        "evidence": base_result["evidence"],
        "recommendations": base_result["recommendations"],
    }
