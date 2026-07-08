from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from failure_detector import detect_failure
from file_parser import UnsupportedFileTypeError, parse_file
from layer_mapper import map_failure_layer_and_height
from report_generator import build_analysis_report

app = FastAPI(title="Abaqus Buildability Failure Analyzer", version="0.1.0")

cors_origins = [
    origin.strip()
    for origin in os.getenv("CORS_ALLOW_ORIGINS", "http://localhost:5173").split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


def _run_analysis(
    parsed_files: list[dict[str, Any]],
    layer_height_mm: float | None,
    total_height_mm: float | None,
    number_of_layers: int | None,
    step_to_layer_relation: bool,
) -> dict[str, Any]:
    base_result = detect_failure(parsed_files)
    failure_layer, failure_height_mm = map_failure_layer_and_height(
        failure_step=base_result["failure_step"],
        step_to_layer_relation=step_to_layer_relation,
        layer_height_mm=layer_height_mm,
        total_height_mm=total_height_mm,
        number_of_layers=number_of_layers,
    )
    report = build_analysis_report(
        base_result=base_result,
        failure_layer=failure_layer,
        failure_height_mm=failure_height_mm,
        uploaded_files=[parsed["file_name"] for parsed in parsed_files],
        user_inputs={
            "layer_height_mm": layer_height_mm,
            "total_height_mm": total_height_mm,
            "number_of_layers": number_of_layers,
            "step_to_layer_relation": step_to_layer_relation,
        },
    )
    return report


@app.post("/analyze")
async def analyze(
    files: list[UploadFile] = File(...),
    layer_height_mm: float | None = Form(None),
    total_height_mm: float | None = Form(None),
    number_of_layers: int | None = Form(None),
    step_to_layer_relation: bool = Form(False),
) -> dict[str, Any]:
    if not files:
        raise HTTPException(status_code=400, detail="No files uploaded.")

    parsed_files: list[dict[str, Any]] = []

    with tempfile.TemporaryDirectory() as temp_dir:
        temp_path = Path(temp_dir)

        for uploaded in files:
            destination = temp_path / uploaded.filename
            destination.write_bytes(await uploaded.read())
            try:
                parsed_files.append(parse_file(destination))
            except UnsupportedFileTypeError as exc:
                raise HTTPException(status_code=400, detail=str(exc)) from exc
            finally:
                await uploaded.close()

    return _run_analysis(
        parsed_files=parsed_files,
        layer_height_mm=layer_height_mm,
        total_height_mm=total_height_mm,
        number_of_layers=number_of_layers,
        step_to_layer_relation=step_to_layer_relation,
    )


@app.post("/analyze/sample")
def analyze_sample(
    layer_height_mm: float | None = None,
    total_height_mm: float | None = None,
    number_of_layers: int | None = None,
    step_to_layer_relation: bool = False,
) -> dict[str, Any]:
    sample_root = Path(__file__).resolve().parent.parent / "sample_data"
    sample_files = [sample_root / "sample.sta", sample_root / "sample.msg", sample_root / "sample_results.csv"]
    parsed_files = [parse_file(path) for path in sample_files]
    return _run_analysis(
        parsed_files=parsed_files,
        layer_height_mm=layer_height_mm,
        total_height_mm=total_height_mm,
        number_of_layers=number_of_layers,
        step_to_layer_relation=step_to_layer_relation,
    )
