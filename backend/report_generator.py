from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


def build_analysis_report(
    base_result: dict[str, Any],
    failure_layer: int | None,
    failure_height_mm: float | None,
    uploaded_files: list[str],
    user_inputs: dict[str, Any],
) -> dict[str, Any]:
    return {
        "project": "Abaqus Buildability Failure Analyzer",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "job_status": base_result["job_status"],
        "failure_detected": base_result["failure_detected"],
        "failure_step": base_result["failure_step"],
        "failure_increment": base_result["failure_increment"],
        "failure_layer": failure_layer,
        "failure_height_mm": failure_height_mm,
        "failure_type": base_result["failure_type"],
        "probable_engineering_interpretation": base_result["probable_engineering_interpretation"],
        "confidence_score": base_result["confidence_score"],
        "warnings_detected": base_result["warnings_detected"],
        "final_abaqus_error_message": base_result["final_abaqus_error_message"],
        "final_abaqus_termination_message": base_result["final_abaqus_termination_message"],
        "root_abaqus_error_before_termination": base_result["root_abaqus_error_before_termination"],
        "evidence_by_file": base_result["evidence_by_file"],
        "recommendations": base_result["recommendations"],
        "uploaded_files": uploaded_files,
        "user_inputs": user_inputs,
    }
