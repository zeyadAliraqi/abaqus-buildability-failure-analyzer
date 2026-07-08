from __future__ import annotations

import re
from typing import Any

WARNING_PATTERNS: dict[str, str] = {
    "too many attempts": r"too\s+many\s+attempts",
    "cutbacks": r"cutbacks?",
    "minimum time increment": r"minimum\s+time\s+increment",
    "failed to converge": r"failed\s+to\s+converge",
    "severe discontinuity iterations": r"severe\s+discontinuity\s+iterations?",
    "excessive distortion": r"excessive\s+distortion",
    "negative eigenvalues": r"negative\s+eigenvalues?",
    "numerical singularity": r"numerical\s+singularity",
    "zero pivot": r"zero\s+pivot",
    "contact convergence problem": r"contact\s+convergence\s+problem",
}

STATUS_PATTERNS: dict[str, str] = {
    "terminated with error": r"(terminated.*error|error\s+in\s+connection\s+to\s+analysis|^\*{0,3}\s*error\b)",
    "analysis aborted": r"analysis\s+aborted",
    "completed": r"(completed\s+successfully|analysis\s+complete)",
    "warning": r"\bwarning\b",
}

INTERPRETATION_RECOMMENDATIONS = {
    "Stable build / no failure": [
        "No final Abaqus termination error was found.",
        "Review warnings trend if present before production decisions.",
    ],
    "Stable build with warnings": [
        "Warnings were detected, but final messages do not indicate fatal termination.",
        "Review solver controls and contact stabilization to reduce warning frequency.",
    ],
    "Contact/convergence failure": [
        "Review contact settings, stabilization controls, and increment strategy.",
        "Reduce step size and refine initial contact/constraint states.",
    ],
    "Mesh/numerical failure": [
        "Inspect mesh quality, singular constraints, and pivot warnings.",
        "Check boundary conditions and element distortion controls.",
    ],
    "Local compression failure": [
        "Investigate compression hotspots and geometry constraints.",
        "Refine local mesh and load application near distorted zones.",
    ],
    "Elastic buckling": [
        "Investigate geometric instability and temporary support strategy.",
        "Increase stiffness and validate imperfection sensitivity.",
    ],
    "Plastic collapse": [
        "Review material plasticity calibration and load increments.",
        "Check stress redistribution near final converged increments.",
    ],
    "Interlayer/interface failure": [
        "Review interface material/cohesion properties between printed layers.",
        "Assess deposition sequence and layer bonding assumptions.",
    ],
    "Tensile failure": [
        "Check tensile stress hotspots and softening parameters.",
        "Confirm boundary conditions are not introducing unintended tension peaks.",
    ],
    "Terminated with error (unclassified)": [
        "A final termination/error message was detected but not classified confidently.",
        "Inspect final .msg/.sta lines and increment history for root cause.",
    ],
}


def _text_chunks(parsed: dict[str, Any]) -> list[str]:
    chunks: list[str] = []
    if isinstance(parsed.get("text"), str):
        chunks.append(parsed["text"])
    if isinstance(parsed.get("csv_text"), str):
        chunks.append(parsed["csv_text"])
    if isinstance(parsed.get("json_text"), str):
        chunks.append(parsed["json_text"])
    return chunks


def detect_warnings_by_file(parsed_files: list[dict[str, Any]]) -> dict[str, list[str]]:
    warnings_by_file: dict[str, list[str]] = {}
    for parsed in parsed_files:
        file_name = parsed["file_name"]
        file_warnings: list[str] = []
        content = "\n".join(_text_chunks(parsed)).lower()
        for warning, pattern in WARNING_PATTERNS.items():
            if re.search(pattern, content, flags=re.IGNORECASE):
                file_warnings.append(warning)
        warnings_by_file[file_name] = sorted(set(file_warnings))
    return warnings_by_file


def _iter_tail_lines(parsed: dict[str, Any]) -> list[str]:
    tail_lines = parsed.get("tail_lines")
    if isinstance(tail_lines, list):
        return [str(line) for line in tail_lines]
    lines = parsed.get("lines")
    if isinstance(lines, list):
        return [str(line) for line in lines[-500:]]
    text = parsed.get("text")
    if isinstance(text, str):
        return text.splitlines()[-500:]
    return []


def determine_final_job_status(parsed_files: list[dict[str, Any]]) -> tuple[str, str | None, str | None]:
    status_priority = [".msg", ".sta"]
    for extension in status_priority:
        for parsed in [p for p in parsed_files if p.get("type") == extension]:
            for line in reversed(_iter_tail_lines(parsed)):
                stripped = line.strip()
                if not stripped:
                    continue
                lowered = stripped.lower()
                if re.search(STATUS_PATTERNS["terminated with error"], lowered, flags=re.IGNORECASE):
                    return ("terminated with error", stripped, parsed["file_name"])
                if re.search(STATUS_PATTERNS["analysis aborted"], lowered, flags=re.IGNORECASE):
                    return ("analysis aborted", stripped, parsed["file_name"])
                if re.search(STATUS_PATTERNS["completed"], lowered, flags=re.IGNORECASE):
                    return ("completed", stripped, parsed["file_name"])
                if re.search(STATUS_PATTERNS["warning"], lowered, flags=re.IGNORECASE):
                    return ("warning", stripped, parsed["file_name"])
    return ("warning", None, None)


def extract_final_abaqus_error_message(parsed_files: list[dict[str, Any]]) -> tuple[str | None, str | None]:
    msg_files = [parsed for parsed in parsed_files if parsed.get("type") == ".msg"]
    for parsed in msg_files:
        for line in reversed(_iter_tail_lines(parsed)):
            stripped = line.strip()
            if not stripped:
                continue
            lowered = stripped.lower()
            if re.search(
                r"(terminated.*error|error\s+in\s+connection\s+to\s+analysis|^\*{0,3}\s*error\b|analysis\s+aborted)",
                lowered,
                flags=re.IGNORECASE,
            ):
                return stripped, parsed["file_name"]
    return None, None


def classify_probable_interpretation(
    final_job_status: str,
    final_error_message: str | None,
    warnings_detected: list[str],
    parsed_files: list[dict[str, Any]],
) -> str:
    if final_job_status == "completed":
        return "Stable build with warnings" if warnings_detected else "Stable build / no failure"

    if final_job_status == "warning":
        return "Stable build with warnings" if warnings_detected else "Stable build / no failure"

    text = " ".join(
        [
            final_error_message or "",
            " ".join(warnings_detected),
            " ".join(" ".join(_text_chunks(parsed)) for parsed in parsed_files),
        ]
    ).lower()

    if re.search(r"(contact|converge|too many attempts|cutbacks|min(imum)? time increment)", text):
        return "Contact/convergence failure"
    if re.search(r"(numerical singularity|zero pivot|negative eigenvalues|severe discontinuity)", text):
        return "Mesh/numerical failure"
    if re.search(r"excessive distortion|compression", text):
        return "Local compression failure"
    if "buckl" in text:
        return "Elastic buckling"
    if "plastic" in text or "yield" in text:
        return "Plastic collapse"
    if "interlayer" in text or "interface" in text:
        return "Interlayer/interface failure"
    if "tension" in text or "tensile" in text:
        return "Tensile failure"
    return "Terminated with error (unclassified)"


def estimate_confidence(final_job_status: str, interpretation: str, has_final_error: bool) -> float:
    if final_job_status == "completed":
        return 0.95 if interpretation == "Stable build / no failure" else 0.85
    if final_job_status == "warning":
        return 0.8
    base = 0.75 if has_final_error else 0.65
    if interpretation == "Terminated with error (unclassified)":
        base -= 0.1
    return round(base, 2)


def extract_last_sta_step_increment(parsed_files: list[dict[str, Any]]) -> tuple[int | None, int | None]:
    sta_files = [parsed for parsed in parsed_files if parsed.get("type") == ".sta"]
    steps = [parsed.get("step") for parsed in sta_files if parsed.get("step") is not None]
    increments = [parsed.get("increment") for parsed in sta_files if parsed.get("increment") is not None]
    if not steps and not increments:
        return None, None
    return (max(steps) if steps else None, max(increments) if increments else None)


def build_evidence_by_file(
    parsed_files: list[dict[str, Any]],
    warnings_by_file: dict[str, list[str]],
    status_message: str | None,
    status_file: str | None,
    final_error_message: str | None,
    final_error_file: str | None,
) -> dict[str, dict[str, Any]]:
    evidence_by_file: dict[str, dict[str, Any]] = {}
    for parsed in parsed_files:
        file_name = parsed["file_name"]
        evidence_by_file[file_name] = {
            "warnings": warnings_by_file.get(file_name, []),
            "status_evidence": status_message if file_name == status_file else None,
            "final_error_message": final_error_message if file_name == final_error_file else None,
        }
    return evidence_by_file


def detect_failure(parsed_files: list[dict[str, Any]]) -> dict[str, Any]:
    warnings_by_file = detect_warnings_by_file(parsed_files)
    warnings_detected = sorted({w for warnings in warnings_by_file.values() for w in warnings})
    final_job_status, status_message, status_file = determine_final_job_status(parsed_files)
    final_error_message, final_error_file = extract_final_abaqus_error_message(parsed_files)
    probable_interpretation = classify_probable_interpretation(
        final_job_status=final_job_status,
        final_error_message=final_error_message,
        warnings_detected=warnings_detected,
        parsed_files=parsed_files,
    )
    failure_step, failure_increment = extract_last_sta_step_increment(parsed_files)
    failure_detected = final_job_status in {"analysis aborted", "terminated with error"}
    recommendations = INTERPRETATION_RECOMMENDATIONS.get(
        probable_interpretation,
        INTERPRETATION_RECOMMENDATIONS["Terminated with error (unclassified)"],
    )
    evidence_by_file = build_evidence_by_file(
        parsed_files=parsed_files,
        warnings_by_file=warnings_by_file,
        status_message=status_message,
        status_file=status_file,
        final_error_message=final_error_message,
        final_error_file=final_error_file,
    )

    return {
        "job_status": final_job_status,
        "failure_detected": failure_detected,
        "failure_step": failure_step,
        "failure_increment": failure_increment,
        "failure_type": probable_interpretation,
        "probable_engineering_interpretation": probable_interpretation,
        "confidence_score": estimate_confidence(
            final_job_status=final_job_status,
            interpretation=probable_interpretation,
            has_final_error=final_error_message is not None,
        ),
        "warnings_detected": warnings_detected,
        "final_abaqus_error_message": final_error_message,
        "evidence_by_file": evidence_by_file,
        "recommendations": recommendations,
        "status_evidence_file": status_file,
        "status_evidence_message": status_message,
        "final_error_file": final_error_file,
    }
