from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pandas as pd

SUPPORTED_EXTENSIONS = {".sta", ".msg", ".dat", ".inp", ".csv", ".json"}
TAIL_LINE_COUNT = 500


class UnsupportedFileTypeError(ValueError):
    """Raised when trying to parse unsupported file types."""


def _extract_step_increment(text: str) -> dict[str, int | None]:
    step_match = re.search(r"\bSTEP\s*(?:=|:)?\s*(\d+)\b", text, flags=re.IGNORECASE)
    inc_match = re.search(
        r"\bINCREMENT\s*(?:=|:)?\s*(\d+)\b", text,
        flags=re.IGNORECASE,
    )
    return {
        "step": int(step_match.group(1)) if step_match else None,
        "increment": int(inc_match.group(1)) if inc_match else None,
    }


def _extract_last_step_increment_from_lines(lines: list[str]) -> dict[str, int | None]:
    step: int | None = None
    increment: int | None = None
    for line in reversed(lines):
        if step is None:
            step_match = re.search(r"\bSTEP\s*(?:=|:)?\s*(\d+)\b", line, flags=re.IGNORECASE)
            if step_match:
                step = int(step_match.group(1))
        if increment is None:
            inc_match = re.search(
                r"\bINCREMENT\s*(?:=|:)?\s*(\d+)\b",
                line,
                flags=re.IGNORECASE,
            )
            if inc_match:
                increment = int(inc_match.group(1))
        if step is not None and increment is not None:
            break
    return {"step": step, "increment": increment}


def parse_text_file(file_path: Path) -> dict[str, Any]:
    text = file_path.read_text(encoding="utf-8", errors="ignore")
    lines = text.splitlines()
    tail_lines = lines[-TAIL_LINE_COUNT:]
    # Tail-first parsing prevents early warnings from being interpreted as final status.
    extracted = _extract_last_step_increment_from_lines(tail_lines)
    if extracted["step"] is None and extracted["increment"] is None:
        extracted = _extract_last_step_increment_from_lines(lines)
    if extracted["step"] is None and extracted["increment"] is None:
        extracted = _extract_step_increment(text)

    return {
        "file_name": file_path.name,
        "type": file_path.suffix.lower(),
        "text": text,
        "lines": lines,
        "tail_lines": tail_lines,
        "step": extracted["step"],
        "increment": extracted["increment"],
        "line_count": len(lines),
    }


def parse_csv_file(file_path: Path) -> dict[str, Any]:
    dataframe = pd.read_csv(file_path)
    lower_columns = {c.lower(): c for c in dataframe.columns}

    step_col = lower_columns.get("step")
    inc_col = lower_columns.get("increment")
    layer_col = lower_columns.get("layer")
    height_col = lower_columns.get("height")

    latest_row = dataframe.iloc[-1].to_dict() if not dataframe.empty else {}
    return {
        "file_name": file_path.name,
        "type": ".csv",
        "columns": list(dataframe.columns),
        "row_count": int(len(dataframe)),
        "latest_row": latest_row,
        "step": int(dataframe[step_col].max()) if step_col else None,
        "increment": int(dataframe[inc_col].max()) if inc_col else None,
        "layer": int(dataframe[layer_col].max()) if layer_col else None,
        "height": float(dataframe[height_col].max()) if height_col else None,
        "csv_text": dataframe.to_csv(index=False),
    }


def parse_json_file(file_path: Path) -> dict[str, Any]:
    payload = json.loads(file_path.read_text(encoding="utf-8", errors="ignore"))
    return {
        "file_name": file_path.name,
        "type": ".json",
        "json": payload,
        "json_text": json.dumps(payload),
    }


def parse_file(file_path: Path) -> dict[str, Any]:
    extension = file_path.suffix.lower()
    if extension not in SUPPORTED_EXTENSIONS:
        raise UnsupportedFileTypeError(f"Unsupported file extension: {extension}")

    if extension in {".sta", ".msg", ".dat", ".inp"}:
        return parse_text_file(file_path)

    if extension == ".csv":
        return parse_csv_file(file_path)

    if extension == ".json":
        return parse_json_file(file_path)

    raise UnsupportedFileTypeError(f"Unsupported file extension: {extension}")


def build_corpus(parsed_files: list[dict[str, Any]]) -> str:
    chunks: list[str] = []
    for parsed in parsed_files:
        if "text" in parsed:
            chunks.append(parsed["text"])
        if "csv_text" in parsed:
            chunks.append(parsed["csv_text"])
        if "json_text" in parsed:
            chunks.append(parsed["json_text"])
    return "\n".join(chunks)
