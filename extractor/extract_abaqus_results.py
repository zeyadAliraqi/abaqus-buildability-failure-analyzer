"""
Placeholder Abaqus ODB extractor.

This first MVP intentionally avoids direct ODB parsing. Use this script as a
future extension point for extracting selected ODB fields into CSV/JSON files
that can be consumed by the backend API.
"""

from pathlib import Path


def extract_from_odb(odb_path: str, output_dir: str) -> None:
    print("ODB extraction is not implemented in MVP v1.")
    print(f"Requested input: {odb_path}")
    print(f"Requested output directory: {output_dir}")
    Path(output_dir).mkdir(parents=True, exist_ok=True)


if __name__ == "__main__":
    extract_from_odb("sample.odb", "sample_data")
