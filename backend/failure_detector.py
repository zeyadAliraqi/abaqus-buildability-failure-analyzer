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
    "analysis aborted": r"analysis\s+aborted",
    "completed successfully": r"completed\s+successfully",
    "error in connection to analysis": r"error\s+in\s+connection\s+to\s+analysis",
}

FAILURE_RECOMMENDATIONS = {
    "Elastic buckling": [
        "Increase section stiffness or add temporary supports.",
        "Reduce layer deposition rate to limit instability during early-age loading.",
    ],
    "Plastic collapse": [
        "Increase material strength parameters or reduce applied load increments.",
        "Refine constitutive model hardening data in the input deck.",
    ],
    "Interlayer/interface failure": [
        "Increase interface cohesion/friction parameters between layers.",
        "Shorten time gap between layer deposits to improve bond strength.",
    ],
    "Local compression failure": [
        "Reduce nozzle-induced local overloading and revise support path.",
        "Increase local mesh refinement in high-compression zones.",
    ],
    "Tensile failure": [
        "Reduce tensile demand by adjusting deposition strategy.",
        "Use material calibration with improved tension softening data.",
    ],
    "Contact/convergence failure": [
        "Relax contact controls and review stabilization settings.",
        "Use smaller time increments and better initial contact states.",
    ],
    "Mesh/numerical failure": [
        "Improve mesh quality and remove highly skewed elements.",
        "Check constraints, pivots, and singularity sources in boundary conditions.",
    ],
    "Stable build / no failure": [
        "No critical failure detected. Continue monitoring warning trends.",
        "Validate with additional load cases before production use.",
    ],
}


def detect_warnings(corpus: str) -> list[str]:
    lowered = corpus.lower()
    matched = [
        warning
        for warning, pattern in WARNING_PATTERNS.items()
        if re.search(pattern, lowered, flags=re.IGNORECASE)
    ]
    return matched


def classify_failure(warnings: list[str], parsed_files: list[dict[str, Any]]) -> str:
    warning_set = set(warnings)

    if not warnings or warning_set == {"completed successfully"}:
        return "Stable build / no failure"

    if any(
        w in warning_set
        for w in {"contact convergence problem", "failed to converge", "too many attempts"}
    ):
        return "Contact/convergence failure"

    if any(
        w in warning_set
        for w in {
            "numerical singularity",
            "zero pivot",
            "negative eigenvalues",
            "severe discontinuity iterations",
        }
    ):
        return "Mesh/numerical failure"

    if "excessive distortion" in warning_set:
        return "Local compression failure"

    # Basic heuristic extensions for first MVP.
    text = " ".join(
        str(parsed.get("latest_row", {})) + " " + str(parsed.get("text", ""))
        for parsed in parsed_files
    ).lower()

    if "buckl" in text:
        return "Elastic buckling"
    if "plastic" in text or "yield" in text:
        return "Plastic collapse"
    if "interlayer" in text or "interface" in text:
        return "Interlayer/interface failure"
    if "tension" in text or "tensile" in text:
        return "Tensile failure"

    if "analysis aborted" in warning_set or "error in connection to analysis" in warning_set:
        return "Mesh/numerical failure"

    return "Contact/convergence failure"


def estimate_confidence(failure_type: str, warnings: list[str]) -> float:
    if failure_type == "Stable build / no failure":
        return 0.95 if "completed successfully" in warnings else 0.75

    warning_weight = min(len(warnings) / 6.0, 1.0)
    return round(0.55 + 0.4 * warning_weight, 2)


def extract_failure_step_increment(parsed_files: list[dict[str, Any]]) -> tuple[int | None, int | None]:
    steps = [parsed.get("step") for parsed in parsed_files if parsed.get("step") is not None]
    increments = [
        parsed.get("increment")
        for parsed in parsed_files
        if parsed.get("increment") is not None
    ]
    return (max(steps) if steps else None, max(increments) if increments else None)


def detect_failure(parsed_files: list[dict[str, Any]], corpus: str) -> dict[str, Any]:
    warnings = detect_warnings(corpus)
    failure_type = classify_failure(warnings, parsed_files)
    step, increment = extract_failure_step_increment(parsed_files)

    failure_detected = failure_type != "Stable build / no failure"
    status = (
        "completed successfully"
        if "completed successfully" in warnings and not failure_detected
        else "analysis aborted"
        if "analysis aborted" in warnings
        else "warning"
        if warnings
        else "unknown"
    )

    evidence = warnings if warnings else ["No recognized warnings found in provided files."]

    return {
        "job_status": status,
        "failure_detected": failure_detected,
        "failure_step": step,
        "failure_increment": increment,
        "failure_type": failure_type,
        "confidence_score": estimate_confidence(failure_type, warnings),
        "evidence": evidence,
        "recommendations": FAILURE_RECOMMENDATIONS[failure_type],
        "warnings": warnings,
    }
